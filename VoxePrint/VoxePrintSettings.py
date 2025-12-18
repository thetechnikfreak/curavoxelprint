# Copyright (c) 2024 VoxePrint
# VoxePrint Settings Extension

from UM.Extension import Extension
from UM.Application import Application
from UM.Logger import Logger
from UM.PluginRegistry import PluginRegistry
from UM.Message import Message

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot, QVariant

import os
import socket
import re
import json
from urllib import request, error


class VoxePrintSettings(Extension, QObject):
    """Extension that adds VoxePrint settings to the Extensions menu."""

    def __init__(self, parent=None):
        QObject.__init__(self, parent)
        Extension.__init__(self)
        
        # Register preferences first
        preferences = Application.getInstance().getPreferences()
        preferences.addPreference("voxeprint/printer_address", "")
        preferences.addPreference("voxeprint/printer_port", 8899)
        preferences.addPreference("voxeprint/auto_start", True)
        # Home Assistant preferences
        preferences.addPreference("voxeprint/ha_url", "")
        preferences.addPreference("voxeprint/ha_token", "")
        preferences.addPreference("voxeprint/ha_entity", "")
        
        self.setMenuName("VoxePrint")
        self.addMenuItem("Configure", self.showSettingsDialog)
        self.addMenuItem("Test Connection", self.testConnection)
        
        self._settings_dialog = None
        self._last_temps = {"hotend": "--", "bed": "--"}
        self._last_progress = 0

    def showSettingsDialog(self):
        """Show the settings dialog."""
        if self._settings_dialog is None:
            self._settings_dialog = self._createSettingsDialog()
        self._settings_dialog.show()

    def _createSettingsDialog(self):
        """Create the QML settings dialog."""
        plugin_path = PluginRegistry.getInstance().getPluginPath(self.getPluginId())
        if plugin_path is None:
            plugin_path = os.path.dirname(os.path.abspath(__file__))
        
        qml_path = os.path.join(plugin_path, "qml", "VoxePrintSettingsDialog.qml")
        Logger.log("i", "VoxePrint: Creating dialog from: {}".format(qml_path))
        
        dialog = Application.getInstance().createQmlComponent(qml_path, {"manager": self})
        if dialog:
            dialog.setProperty("manager", self)
            Logger.log("i", "VoxePrint: Dialog created and manager set")
        else:
            Logger.log("e", "VoxePrint: Failed to create dialog!")
        return dialog

    printerAddressChanged = pyqtSignal()
    printerPortChanged = pyqtSignal()
    autoStartChanged = pyqtSignal()
    haUrlChanged = pyqtSignal()
    haTokenChanged = pyqtSignal()
    haEntityChanged = pyqtSignal()

    @pyqtProperty(str, notify=printerAddressChanged)
    def printerAddress(self):
        return Application.getInstance().getPreferences().getValue("voxeprint/printer_address") or ""

    @pyqtSlot(str)
    def setPrinterAddress(self, address):
        Application.getInstance().getPreferences().setValue("voxeprint/printer_address", address)
        self.printerAddressChanged.emit()
        Logger.log("i", "VoxePrint: Printer address set to: {}".format(address))

    @pyqtProperty(int, notify=printerPortChanged)
    def printerPort(self):
        return int(Application.getInstance().getPreferences().getValue("voxeprint/printer_port") or 8899)

    @pyqtSlot(int)
    def setPrinterPort(self, port):
        Application.getInstance().getPreferences().setValue("voxeprint/printer_port", port)
        self.printerPortChanged.emit()
        Logger.log("i", "VoxePrint: Printer port set to: {}".format(port))

    @pyqtProperty(bool, notify=autoStartChanged)
    def autoStart(self):
        val = Application.getInstance().getPreferences().getValue("voxeprint/auto_start")
        if val is None:
            return True
        return bool(val)

    @pyqtSlot(bool)
    def setAutoStart(self, auto_start):
        Application.getInstance().getPreferences().setValue("voxeprint/auto_start", auto_start)
        self.autoStartChanged.emit()
        Logger.log("i", "VoxePrint: Auto-start set to: {}".format(auto_start))

    # Home Assistant properties
    @pyqtProperty(str, notify=haUrlChanged)
    def haUrl(self):
        return Application.getInstance().getPreferences().getValue("voxeprint/ha_url") or ""

    @pyqtSlot(str)
    def setHaUrl(self, url):
        Application.getInstance().getPreferences().setValue("voxeprint/ha_url", url)
        self.haUrlChanged.emit()

    @pyqtProperty(str, notify=haTokenChanged)
    def haToken(self):
        return Application.getInstance().getPreferences().getValue("voxeprint/ha_token") or ""

    @pyqtSlot(str)
    def setHaToken(self, token):
        Application.getInstance().getPreferences().setValue("voxeprint/ha_token", token)
        self.haTokenChanged.emit()

    @pyqtProperty(str, notify=haEntityChanged)
    def haEntity(self):
        return Application.getInstance().getPreferences().getValue("voxeprint/ha_entity") or ""

    @pyqtSlot(str)
    def setHaEntity(self, entity):
        Application.getInstance().getPreferences().setValue("voxeprint/ha_entity", entity)
        self.haEntityChanged.emit()

    @pyqtSlot(result=bool)
    def turnPrinterOn(self):
        """Turn on the printer via Home Assistant smart switch."""
        return self._callHomeAssistant("turn_on")

    @pyqtSlot(result=bool)
    def turnPrinterOff(self):
        """Turn off the printer via Home Assistant smart switch."""
        return self._callHomeAssistant("turn_off")

    def _callHomeAssistant(self, action):
        """Call Home Assistant API to control the smart switch."""
        ha_url = self.haUrl.rstrip('/')
        ha_token = self.haToken
        ha_entity = self.haEntity
        
        if not ha_url or not ha_token or not ha_entity:
            Message("Home Assistant not configured", title="VoxePrint").show()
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
                    Message("Printer {}".format("turned on" if action == "turn_on" else "turned off"), title="VoxePrint").show()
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

    @pyqtSlot(str, int, bool, str, str, str)
    def saveAllSettingsAndConnect(self, address, port, auto_start, ha_url, ha_token, ha_entity):
        """Save all settings including Home Assistant and trigger connection."""
        prefs = Application.getInstance().getPreferences()
        prefs.setValue("voxeprint/printer_address", address)
        prefs.setValue("voxeprint/printer_port", port)
        prefs.setValue("voxeprint/auto_start", auto_start)
        prefs.setValue("voxeprint/ha_url", ha_url)
        prefs.setValue("voxeprint/ha_token", ha_token)
        prefs.setValue("voxeprint/ha_entity", ha_entity)
        
        self.printerAddressChanged.emit()
        self.printerPortChanged.emit()
        self.autoStartChanged.emit()
        self.haUrlChanged.emit()
        self.haTokenChanged.emit()
        self.haEntityChanged.emit()
        
        Logger.log("i", "VoxePrint: All settings saved")
        
        # Trigger connection on the output device
        from cura.CuraApplication import CuraApplication
        output_device_manager = CuraApplication.getInstance().getOutputDeviceManager()
        try:
            voxeprint_device = output_device_manager.getOutputDevice("voxeprint")
            if voxeprint_device:
                voxeprint_device.connect()
                Logger.log("i", "VoxePrint: Connection initiated")
        except Exception as e:
            Logger.log("w", "VoxePrint: Could not initiate connection: {}".format(str(e)))

    @pyqtSlot(str, int, bool)
    def saveSettingsAndConnect(self, address, port, auto_start):
        """Save all settings and trigger connection."""
        Application.getInstance().getPreferences().setValue("voxeprint/printer_address", address)
        Application.getInstance().getPreferences().setValue("voxeprint/printer_port", port)
        Application.getInstance().getPreferences().setValue("voxeprint/auto_start", auto_start)
        
        self.printerAddressChanged.emit()
        self.printerPortChanged.emit()
        self.autoStartChanged.emit()
        
        Logger.log("i", "VoxePrint: Settings saved - Address: {}, Port: {}, AutoStart: {}".format(address, port, auto_start))
        
        # Trigger connection on the output device
        from cura.CuraApplication import CuraApplication
        output_device_manager = CuraApplication.getInstance().getOutputDeviceManager()
        try:
            voxeprint_device = output_device_manager.getOutputDevice("voxeprint")
            if voxeprint_device:
                voxeprint_device.connect()
                Logger.log("i", "VoxePrint: Connection initiated")
        except Exception as e:
            Logger.log("w", "VoxePrint: Could not initiate connection: {}".format(str(e)))

    def _sendCommand(self, sock, cmd):
        """Send command and get response."""
        sock.sendall((cmd + '\r\n').encode('ascii'))
        try:
            response = sock.recv(4096).decode()
            return response
        except:
            return ""

    @pyqtSlot(result=str)
    def getPrinterStatus(self):
        """Get printer status information."""
        address = self.printerAddress
        port = self.printerPort
        
        if not address:
            return "Error: No printer address configured"
        
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(5)
                s.connect((address, port))
                
                status_lines = []
                
                # Request control
                resp = self._sendCommand(s, '~M601 S1')
                status_lines.append("=== Connected to {} ===".format(address))
                
                # Get printer info
                resp = self._sendCommand(s, '~M115')
                status_lines.append("\n--- Printer Info ---")
                status_lines.append(resp.strip())
                
                # Get temperatures
                resp = self._sendCommand(s, '~M105')
                status_lines.append("\n--- Temperatures ---")
                status_lines.append(resp.strip())
                self._parseTemperatures(resp)
                
                # Get print status
                resp = self._sendCommand(s, '~M27')
                status_lines.append("\n--- Print Status ---")
                status_lines.append(resp.strip())
                self._parseProgress(resp)
                
                # Get endstops
                resp = self._sendCommand(s, '~M119')
                status_lines.append("\n--- Endstops ---")
                status_lines.append(resp.strip())
                
                # Get position
                resp = self._sendCommand(s, '~M114')
                status_lines.append("\n--- Position ---")
                status_lines.append(resp.strip())
                
                # Disconnect
                self._sendCommand(s, '~M602')
                
                return '\n'.join(status_lines)
                
        except socket.timeout:
            return "Error: Connection timeout\nCheck if printer is on"
        except ConnectionRefusedError:
            return "Error: Connection refused\nCheck IP address: {}:{}".format(address, port)
        except Exception as e:
            return "Error: {}".format(str(e))

    def _parseTemperatures(self, response):
        """Parse temperature response."""
        try:
            # Format: T:200/200 B:60/60 or similar
            hotend_match = re.search(r'T:(\d+)', response)
            bed_match = re.search(r'B:(\d+)', response)
            
            if hotend_match:
                self._last_temps["hotend"] = hotend_match.group(1)
            if bed_match:
                self._last_temps["bed"] = bed_match.group(1)
        except:
            pass

    def _parseProgress(self, response):
        """Parse print progress response."""
        try:
            # Format varies, look for percentage or byte progress
            percent_match = re.search(r'(\d+)%', response)
            if percent_match:
                self._last_progress = int(percent_match.group(1))
            else:
                # Try byte format: SD printing byte X/Y
                byte_match = re.search(r'(\d+)/(\d+)', response)
                if byte_match:
                    current = int(byte_match.group(1))
                    total = int(byte_match.group(2))
                    if total > 0:
                        self._last_progress = int((current / total) * 100)
        except:
            pass

    @pyqtSlot(result=QVariant)
    def getTemperatures(self):
        """Return last known temperatures."""
        return self._last_temps

    @pyqtSlot(result=int)
    def getPrintProgress(self):
        """Return last known print progress."""
        return self._last_progress

    @pyqtSlot()
    def pausePrint(self):
        """Pause the current print."""
        self._sendPrinterCommand('~M25', "Print paused")

    @pyqtSlot()
    def resumePrint(self):
        """Resume the current print."""
        self._sendPrinterCommand('~M24', "Print resumed")

    @pyqtSlot()
    def stopPrint(self):
        """Stop the current print."""
        self._sendPrinterCommand('~M26', "Print stopped")

    def _sendPrinterCommand(self, cmd, success_msg):
        """Send a single command to the printer."""
        address = self.printerAddress
        port = self.printerPort
        
        if not address:
            Message("No printer address configured", title="VoxePrint").show()
            return
        
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(5)
                s.connect((address, port))
                
                self._sendCommand(s, '~M601 S1')  # Request control
                self._sendCommand(s, cmd)          # Send command
                self._sendCommand(s, '~M602')      # Disconnect
                
                Message(success_msg, title="VoxePrint").show()
                
        except Exception as e:
            Message("Error: {}".format(str(e)), title="VoxePrint Error").show()

    @pyqtSlot(result=str)
    def testConnection(self):
        """Test connection to the printer."""
        address = self.printerAddress
        port = self.printerPort
        
        if not address:
            Message("Please enter a printer IP address first.", title="VoxePrint").show()
            return "No address"
        
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(5)
                s.connect((address, port))
                
                # Request control
                s.sendall(b'~M601 S1\r\n')
                response = s.recv(4096).decode()
                
                # Disconnect
                s.sendall(b'~M602\r\n')
                try:
                    s.recv(4096)
                except:
                    pass
                
                if 'ok' in response.lower():
                    Message("Connection successful!\nPrinter responded at {}:{}".format(address, port), 
                            title="VoxePrint").show()
                    return "Success"
                else:
                    Message("Printer found but unexpected response:\n{}".format(response[:100]), 
                            title="VoxePrint").show()
                    return "Unexpected response"
                    
        except socket.timeout:
            Message("Connection timeout.\nCheck if printer is on and IP is correct:\n{}:{}".format(address, port), 
                    title="VoxePrint Error").show()
            return "Timeout"
        except ConnectionRefusedError:
            Message("Connection refused.\nPrinter may be off or IP incorrect:\n{}:{}".format(address, port), 
                    title="VoxePrint Error").show()
            return "Refused"
        except Exception as e:
            Message("Connection error: {}".format(str(e)), title="VoxePrint Error").show()
            Logger.log("e", "VoxePrint connection test error: {}".format(str(e)))
            return "Error"
