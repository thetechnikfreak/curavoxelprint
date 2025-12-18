# Copyright (c) 2024 VoxePrint
# VoxePrint Output Device Plugin

from UM.OutputDevice.OutputDevicePlugin import OutputDevicePlugin
from UM.Application import Application
from UM.Logger import Logger

from .VoxePrintOutputDevice import VoxePrintOutputDevice


class VoxePrintOutputDevicePlugin(OutputDevicePlugin):
    """Plugin that manages VoxePrint output devices for Voxelab printers."""

    def __init__(self):
        super().__init__()
        self._output_device = None

    def start(self):
        """Called when the plugin starts. Creates the output device."""
        self._output_device = VoxePrintOutputDevice()
        self.getOutputDeviceManager().addOutputDevice(self._output_device)
        Logger.log("i", "VoxePrint output device plugin started")

    def stop(self):
        """Called when the plugin stops. Removes the output device."""
        if self._output_device:
            self.getOutputDeviceManager().removeOutputDevice(self._output_device.getId())
            self._output_device = None
        Logger.log("i", "VoxePrint output device plugin stopped")
