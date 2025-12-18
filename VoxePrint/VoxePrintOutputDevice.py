# Copyright (c) 2024 VoxePrint
# VoxePrint Output Device with Monitor Integration

import socket
import zlib
import os
import time
import re
import json
from io import BytesIO
from threading import Thread, Timer
from urllib import request, error

from UM.Logger import Logger
from UM.Message import Message
from UM.Application import Application
from UM.Signal import Signal, signalemitter
from UM.PluginRegistry import PluginRegistry

from cura.CuraApplication import CuraApplication
from cura.PrinterOutput.PrinterOutputDevice import PrinterOutputDevice, ConnectionState
from cura.PrinterOutput.Models.PrinterOutputModel import PrinterOutputModel
from cura.PrinterOutput.Models.PrintJobOutputModel import PrintJobOutputModel

from PyQt6.QtCore import pyqtProperty, pyqtSignal, pyqtSlot, QTimer


class OkNotReceived(Exception):
    def __init__(self, msg):
        self.message = msg
        super().__init__(self.message)


class VoxePrintOutputDevice(PrinterOutputDevice):
    """Output device that sends G-code to Voxelab printers over WiFi with monitoring."""

    printerStatusChanged = pyqtSignal()

    def __init__(self):
        super().__init__("voxeprint", connection_type=3)  # 3 = NetworkConnection
        
        self.setName("VoxePrint")
        self.setShortDescription("Send to Voxelab")
        self.setDescription("Send G-code to Voxelab printer over WiFi")
        self.setIconName("print")
        self.setPriority(2)
        
        self._printer_address = ""
        self._printer_port = 8899
        self._is_uploading = False
        self._auto_start = True
        
        # Monitor data
        self._hotend_temp = 0
        self._hotend_target = 0
        self._bed_temp = 0
        self._bed_target = 0
        self._print_progress = 0
        self._print_state = "idle"
        self._current_file = ""
        self._is_connected = False
        
        # Update timer
        self._update_timer = QTimer()
        self._update_timer.setInterval(15000)  # 15 seconds
        self._update_timer.timeout.connect(self._updateStatus)
        
        # Load settings
        self._loadSettings()
        
        # Listen for preference changes
        preferences = Application.getInstance().getPreferences()
        preferences.preferenceChanged.connect(self._onPreferenceChanged)
        
        # Monitor QML path
        plugin_path = os.path.dirname(os.path.abspath(__file__))
        self._monitor_view_qml_path = os.path.join(plugin_path, "qml", "VoxePrintMonitor.qml")
        
        # Auto-connect after Cura finishes loading
        self._startup_timer = QTimer()
        self._startup_timer.setSingleShot(True)
        self._startup_timer.setInterval(3000)  # Wait 3 seconds after startup
        self._startup_timer.timeout.connect(self._autoConnectOnStartup)
        self._startup_timer.start()

    def _autoConnectOnStartup(self):
        """Automatically connect to printer when Cura starts."""
        if self._printer_address:
            Logger.log("i", "VoxePrint: Auto-connecting to printer at {}".format(self._printer_address))
            self.connect()

    def _onPreferenceChanged(self, preference):
        """Called when any preference changes."""
        if preference.startswith("voxeprint/"):
            Logger.log("i", "VoxePrint: Preference changed: {}".format(preference))
            self._loadSettings()

    def _loadSettings(self):
        """Load printer settings from Cura preferences."""
        preferences = Application.getInstance().getPreferences()
        preferences.addPreference("voxeprint/printer_address", "")
        preferences.addPreference("voxeprint/printer_port", 8899)
        preferences.addPreference("voxeprint/auto_start", True)
        preferences.addPreference("voxeprint/ha_url", "")
        preferences.addPreference("voxeprint/ha_token", "")
        preferences.addPreference("voxeprint/ha_entity", "")
        
        self._printer_address = str(preferences.getValue("voxeprint/printer_address") or "").strip()
        self._printer_port = int(preferences.getValue("voxeprint/printer_port") or 8899)
        self._auto_start = preferences.getValue("voxeprint/auto_start")
        
        Logger.log("i", "VoxePrint: Loaded settings - Address: '{}', Port: {}".format(
            self._printer_address, self._printer_port))

    # ===== Home Assistant Power Control =====
    
    @pyqtSlot()
    def turnPrinterOn(self):
        """Turn on the printer via Home Assistant smart switch."""
        self._callHomeAssistant("turn_on")

    @pyqtSlot()
    def turnPrinterOff(self):
        """Turn off the printer via Home Assistant smart switch."""
        self._callHomeAssistant("turn_off")

    def _callHomeAssistant(self, action):
        """Call Home Assistant API to control the smart switch."""
        preferences = Application.getInstance().getPreferences()
        ha_url = str(preferences.getValue("voxeprint/ha_url") or "").strip().rstrip('/')
        ha_token = str(preferences.getValue("voxeprint/ha_token") or "").strip()
        ha_entity = str(preferences.getValue("voxeprint/ha_entity") or "").strip()
        
        if not ha_url or not ha_token or not ha_entity:
            Message("Home Assistant not configured.\nGo to Extensions → VoxePrint → Configure", 
                   title="VoxePrint").show()
            return False
        
        try:
            # Determine service based on entity type
            domain = ha_entity.split('.')[0] if '.' in ha_entity else 'switch'
            url = "{}/api/services/{}/{}".format(ha_url, domain, action)
            
            data = json.dumps({"entity_id": ha_entity}).encode('utf-8')
            
            req = request.Request(url, data=data, method='POST')
            req.add_header('Authorization', 'Bearer ' + ha_token)
            req.add_header('Content-Type', 'application/json')
            
            with request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    Logger.log("i", "VoxePrint: Home Assistant {} successful".format(action))
                    Message("Printer {}".format("turned ON" if action == "turn_on" else "turned OFF"), 
                           title="VoxePrint").show()
                    return True
        except error.HTTPError as e:
            Logger.log("e", "VoxePrint: Home Assistant HTTP error: {}".format(e))
            Message("Home Assistant error: {}".format(e.reason), title="VoxePrint").show()
        except error.URLError as e:
            Logger.log("e", "VoxePrint: Home Assistant connection error: {}".format(e))
            Message("Cannot connect to Home Assistant", title="VoxePrint").show()
        except Exception as e:
            Logger.log("e", "VoxePrint: Home Assistant error: {}".format(e))
            Message("Error: {}".format(str(e)), title="VoxePrint").show()
        return False

    # ===== Connection Methods =====
    
    def connect(self):
        """Connect to the printer and start monitoring."""
        self._loadSettings()
        
        if not self._printer_address:
            self.setConnectionState(ConnectionState.Error)
            Message("Please configure printer IP in Extensions → VoxePrint → Configure", 
                    title="VoxePrint").show()
            return
        
        self.setConnectionState(ConnectionState.Connecting)
        
        # Test connection in background
        thread = Thread(target=self._doConnect)
        thread.daemon = True
        thread.start()

    def _doConnect(self):
        """Perform connection test."""
        if self._testConnection():
            self._is_connected = True
            self.setConnectionState(ConnectionState.Connected)
            self._update_timer.start()
            self.printerStatusChanged.emit()
        else:
            self._is_connected = False
            self.setConnectionState(ConnectionState.Error)

    def disconnect(self):
        """Disconnect from the printer."""
        self._update_timer.stop()
        self._is_connected = False
        self.setConnectionState(ConnectionState.Closed)

    def _testConnection(self):
        """Test if we can connect to the printer."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(5)
                s.connect((self._printer_address, self._printer_port))
                s.sendall(b'~M601 S1\r\n')
                response = s.recv(4096).decode()
                s.sendall(b'~M602\r\n')
                try:
                    s.recv(4096)
                except:
                    pass
                return 'ok' in response.lower()
        except Exception as e:
            Logger.log("w", "VoxePrint connection test failed: {}".format(str(e)))
            return False

    def _updateStatus(self):
        """Fetch status from printer."""
        if self._is_uploading or not self._printer_address:
            return
            
        thread = Thread(target=self._doUpdateStatus)
        thread.daemon = True
        thread.start()

    def _doUpdateStatus(self):
        """Actually fetch the status (runs in thread)."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(5)
                s.connect((self._printer_address, self._printer_port))
                
                # Request control
                s.sendall(b'~M601 S1\r\n')
                s.recv(4096)
                
                # Get temperatures
                s.sendall(b'~M105\r\n')
                temp_response = s.recv(4096).decode()
                self._parseTemperatures(temp_response)
                
                # Get print status
                s.sendall(b'~M27\r\n')
                progress_response = s.recv(4096).decode()
                self._parseProgress(progress_response)
                
                # Disconnect
                s.sendall(b'~M602\r\n')
                
                self._is_connected = True
                self.printerStatusChanged.emit()
                
        except Exception as e:
            Logger.log("d", "VoxePrint status update failed: {}".format(str(e)))
            self._is_connected = False
            self.printerStatusChanged.emit()

    def _parseTemperatures(self, response):
        """Parse M105 temperature response."""
        try:
            Logger.log("d", "VoxePrint: Temperature response: {}".format(response))
            
            # Try different formats: T:25 /200, T:25/200, T0:25 /200
            hotend_match = re.search(r'T\d?:([\d.]+)\s*/\s*([\d.]+)', response)
            if not hotend_match:
                hotend_match = re.search(r'T\d?:([\d.]+)', response)
            
            bed_match = re.search(r'B:([\d.]+)\s*/\s*([\d.]+)', response)
            if not bed_match:
                bed_match = re.search(r'B:([\d.]+)', response)
            
            if hotend_match:
                self._hotend_temp = int(float(hotend_match.group(1)))
                if hotend_match.lastindex >= 2 and hotend_match.group(2):
                    self._hotend_target = int(float(hotend_match.group(2)))
                Logger.log("d", "VoxePrint: Hotend: {} / {}".format(self._hotend_temp, self._hotend_target))
                    
            if bed_match:
                self._bed_temp = int(float(bed_match.group(1)))
                if bed_match.lastindex >= 2 and bed_match.group(2):
                    self._bed_target = int(float(bed_match.group(2)))
                Logger.log("d", "VoxePrint: Bed: {} / {}".format(self._bed_temp, self._bed_target))
        except Exception as e:
            Logger.log("w", "VoxePrint: Error parsing temperatures: {}".format(e))

    def _parseProgress(self, response):
        """Parse M27 print progress response."""
        try:
            if 'not printing' in response.lower() or 'not sd printing' in response.lower():
                self._print_state = "idle"
                self._print_progress = 0
                return
                
            byte_match = re.search(r'(\d+)/(\d+)', response)
            if byte_match:
                current = int(byte_match.group(1))
                total = int(byte_match.group(2))
                if total > 0:
                    self._print_progress = int((current / total) * 100)
                    self._print_state = "printing"
                    
            percent_match = re.search(r'(\d+)%', response)
            if percent_match:
                self._print_progress = int(percent_match.group(1))
                self._print_state = "printing"
        except:
            pass

    # ===== QML Properties =====
    
    @pyqtProperty(int, notify=printerStatusChanged)
    def hotendTemperature(self):
        return self._hotend_temp
    
    @pyqtProperty(int, notify=printerStatusChanged)
    def hotendTargetTemperature(self):
        return self._hotend_target
    
    @pyqtProperty(int, notify=printerStatusChanged)
    def bedTemperature(self):
        return self._bed_temp
    
    @pyqtProperty(int, notify=printerStatusChanged)
    def bedTargetTemperature(self):
        return self._bed_target
    
    @pyqtProperty(int, notify=printerStatusChanged)
    def printProgress(self):
        return self._print_progress
    
    @pyqtProperty(str, notify=printerStatusChanged)
    def printState(self):
        return self._print_state
    
    @pyqtProperty(str, notify=printerStatusChanged)
    def printerAddress(self):
        return self._printer_address if self._printer_address else "Not configured"
    
    @pyqtProperty(bool, notify=printerStatusChanged)
    def isVoxePrintConnected(self):
        return self._is_connected

    # ===== QML Slots =====
    
    @pyqtSlot()
    def refreshStatus(self):
        """Manual refresh of printer status."""
        self._loadSettings()
        if self._printer_address:
            Logger.log("d", "VoxePrint: Refreshing status...")
            self._updateStatus()
        else:
            Logger.log("d", "VoxePrint: No printer address configured")

    @pyqtSlot()
    def connectToPrinter(self):
        """Connect button handler."""
        self.connect()

    @pyqtSlot()
    def pausePrint(self):
        """Pause the print."""
        self._sendSingleCommand('~M25', "Print paused")

    @pyqtSlot()
    def resumePrint(self):
        """Resume the print."""
        self._sendSingleCommand('~M24', "Print resumed")

    @pyqtSlot()
    def cancelPrint(self):
        """Cancel the print."""
        self._sendSingleCommand('~M26', "Print cancelled")

    def _sendSingleCommand(self, cmd, success_msg):
        """Send a single command."""
        if not self._printer_address:
            Message("Please configure printer IP first", title="VoxePrint").show()
            return
            
        def do_send():
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(5)
                    s.connect((self._printer_address, self._printer_port))
                    s.sendall(b'~M601 S1\r\n')
                    s.recv(4096)
                    s.sendall((cmd + '\r\n').encode('ascii'))
                    s.recv(4096)
                    s.sendall(b'~M602\r\n')
                    Message(success_msg, title="VoxePrint").show()
            except Exception as e:
                Message("Error: {}".format(str(e)), title="VoxePrint Error").show()
        
        thread = Thread(target=do_send)
        thread.daemon = True
        thread.start()

    # ===== Print Job Sending =====

    def requestWrite(self, nodes, file_name=None, limit_mimetypes=False, file_handler=None, filter_by_machine=False, **kwargs):
        """Called when user clicks the output device button."""
        
        if self._is_uploading:
            Message("An upload is already in progress.", title="VoxePrint").show()
            return
        
        self._loadSettings()
        
        if not self._printer_address:
            Message(
                "Please configure the printer IP address.\n\n"
                "Go to: Extensions → VoxePrint → Configure",
                title="VoxePrint Configuration Required",
                lifetime=0
            ).show()
            return
        
        scene = CuraApplication.getInstance().getController().getScene()
        gcode_dict = getattr(scene, "gcode_dict", None)
        
        if gcode_dict is None:
            Message("No G-code available. Please slice the model first.", title="VoxePrint").show()
            return
        
        active_build_plate_id = CuraApplication.getInstance().getMultiBuildPlateModel().activeBuildPlate
        gcode_list = gcode_dict.get(active_build_plate_id, None)
        
        if gcode_list is None:
            Message("No G-code available for current build plate.", title="VoxePrint").show()
            return
        
        gcode = "\n".join(gcode_list)
        
        if file_name is None:
            job_name = CuraApplication.getInstance().getPrintInformation().jobName
            file_name = "{}.gcode".format(job_name)
        elif not file_name.endswith(".gcode"):
            file_name += ".gcode"
        
        file_name = file_name.replace(" ", "_")
        
        thread = Thread(target=self._sendToPrinter, args=(gcode, file_name))
        thread.daemon = True
        thread.start()

    def _sendCommand(self, sock, cmd):
        """Send command to printer."""
        sock.sendall(cmd)
        response = sock.recv(4096).decode()
        
        if 'ok' not in response.lower():
            raise OkNotReceived('OK not received: {}'.format(response[:100]))
        
        return response

    def _runCommandList(self, sock, cmd_list):
        """Send list of commands."""
        for cmd in cmd_list:
            cmd += '\r\n'
            self._sendCommand(sock, cmd.encode('ascii'))

    def _sendToPrinter(self, gcode, filename):
        """Send G-code to printer."""
        self._is_uploading = True
        self._update_timer.stop()
        
        progress_message = Message(
            "Connecting to {}:{}...".format(self._printer_address, self._printer_port),
            title="VoxePrint",
            progress=-1,
            lifetime=0,
            dismissable=False
        )
        progress_message.show()
        
        try:
            init_commands = ['~M601 S1', '~M115', '~M119']
            
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(30)
                s.connect((self._printer_address, self._printer_port))
                
                progress_message.setText("Initializing printer...")
                self._runCommandList(s, init_commands)
                
                gcode_bytes = gcode.encode('utf-8')
                size = len(gcode_bytes)
                
                progress_message.setText("Uploading {}...".format(filename))
                progress_message.setProgress(0)
                
                cmd = '~M28 {} 0:/user/{}\r\n'.format(size, filename).encode('utf-8')
                self._sendCommand(s, cmd)
                
                offset = 0
                count = 0
                chunk_size = 4096
                
                while offset < size:
                    buffer = gcode_bytes[offset:offset + chunk_size]
                    buf_len = len(buffer)
                    
                    head = bytes.fromhex('5a5aa5a5')
                    cnt = count.to_bytes(4, byteorder='big')
                    length = buf_len.to_bytes(4, byteorder='big')
                    crc = zlib.crc32(buffer).to_bytes(4, byteorder='big')
                    
                    bio = BytesIO()
                    bio.write(head)
                    bio.write(cnt)
                    bio.write(length)
                    bio.write(crc)
                    bio.write(buffer)
                    
                    if buf_len < 4096:
                        bio.write(bytearray(4096 - buf_len))
                    
                    bio.seek(0)
                    s.sendall(bio.getvalue())
                    
                    response = s.recv(4096).decode()
                    if 'ok' not in response.lower():
                        raise OkNotReceived('OK not received')
                    
                    offset += buf_len
                    count += 1
                    
                    progress = int((offset / size) * 100)
                    progress_message.setProgress(progress)
                
                progress_message.setText("Finalizing...")
                time.sleep(0.5)
                
                final_commands = ['~M29']
                
                if self._auto_start:
                    final_commands.append('~M23 0:/user/{}'.format(filename))
                    self._current_file = filename
                
                final_commands.extend(['~M119', '~M602'])
                self._runCommandList(s, final_commands)
            
            progress_message.hide()
            
            if self._auto_start:
                Message("Print job '{}' started!".format(filename), title="VoxePrint").show()
            else:
                Message("File '{}' uploaded.".format(filename), title="VoxePrint").show()
                
        except socket.timeout:
            progress_message.hide()
            Message("Connection timeout.", title="VoxePrint Error").show()
            
        except ConnectionRefusedError:
            progress_message.hide()
            Message("Connection refused. Is printer on?", title="VoxePrint Error").show()
            
        except OkNotReceived as e:
            progress_message.hide()
            Message("Communication error: {}".format(e.message), title="VoxePrint Error").show()
            
        except Exception as e:
            progress_message.hide()
            Message("Error: {}".format(str(e)), title="VoxePrint Error").show()
            Logger.log("e", "VoxePrint error: {}".format(str(e)))
            
        finally:
            self._is_uploading = False
            if self._is_connected:
                self._update_timer.start()
