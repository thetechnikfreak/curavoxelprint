# Copyright (c) 2024 VoxePrint
# VoxePrint Cura Plugin - Send G-code to Voxelab printers over WiFi

from . import VoxePrintOutputDevicePlugin
from . import VoxePrintSettings


def getMetaData():
    return {}


def register(app):
    return {
        "output_device": VoxePrintOutputDevicePlugin.VoxePrintOutputDevicePlugin(),
        "extension": VoxePrintSettings.VoxePrintSettings()
    }
