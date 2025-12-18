// Copyright (c) 2024 VoxePrint
// VoxePrint Monitor Component for Cura's Monitor Tab

import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

import UM 1.5 as UM
import Cura 1.1 as Cura

Component {
    Item {
        id: monitorRoot
        
        property var outputDevice: Cura.MachineManager.printerOutputDevices.length > 0 ? Cura.MachineManager.printerOutputDevices[0] : null
        
        anchors.fill: parent

        // Main content
        Rectangle {
            anchors.centerIn: parent
            width: Math.min(parent.width - 40, 600)
            height: contentColumn.height + 40
            color: UM.Theme.getColor("main_background")
            radius: 8
            border.color: "#cccccc"
            border.width: 1

            ColumnLayout {
                id: contentColumn
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 20
                spacing: 20

                // Header
                RowLayout {
                    Layout.fillWidth: true
                    
                    Label {
                        text: "VoxePrint Monitor"
                        font.pixelSize: 20
                        font.bold: true
                        color: UM.Theme.getColor("text")
                    }
                    
                    Item { Layout.fillWidth: true }
                    
                    // Connection status indicator
                    Rectangle {
                        width: 12
                        height: 12
                        radius: 6
                        color: outputDevice && outputDevice.isVoxePrintConnected ? "#4CAF50" : "#F44336"
                    }
                    
                    Label {
                        text: outputDevice && outputDevice.isVoxePrintConnected ? "Connected" : "Disconnected"
                        font.pixelSize: 12
                        color: UM.Theme.getColor("text_inactive")
                    }
                }

                // Printer address
                Label {
                    text: "Printer: " + (outputDevice ? outputDevice.printerAddress : "Not configured")
                    font.pixelSize: 13
                    color: UM.Theme.getColor("text_inactive")
                }

                // Separator
                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: "#cccccc"
                }

                // Temperature Section
                Label {
                    text: "Temperatures"
                    font.pixelSize: 16
                    font.bold: true
                    color: UM.Theme.getColor("text")
                }

                GridLayout {
                    columns: 4
                    columnSpacing: 30
                    rowSpacing: 10
                    Layout.fillWidth: true

                    // Hotend
                    Label {
                        text: "Hotend:"
                        font.pixelSize: 14
                        color: UM.Theme.getColor("text")
                    }
                    Label {
                        text: (outputDevice ? outputDevice.hotendTemperature : 0) + " / " + 
                              (outputDevice ? outputDevice.hotendTargetTemperature : 0) + " °C"
                        font.pixelSize: 14
                        font.bold: true
                        color: "#FF5722"
                    }

                    // Bed
                    Label {
                        text: "Bed:"
                        font.pixelSize: 14
                        color: UM.Theme.getColor("text")
                    }
                    Label {
                        text: (outputDevice ? outputDevice.bedTemperature : 0) + " / " + 
                              (outputDevice ? outputDevice.bedTargetTemperature : 0) + " °C"
                        font.pixelSize: 14
                        font.bold: true
                        color: "#FF9800"
                    }
                }

                // Separator
                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: "#cccccc"
                }

                // Print Progress Section
                Label {
                    text: "Print Progress"
                    font.pixelSize: 16
                    font.bold: true
                    color: UM.Theme.getColor("text")
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15

                    Label {
                        text: outputDevice ? outputDevice.printState.charAt(0).toUpperCase() + outputDevice.printState.slice(1) : "Idle"
                        font.pixelSize: 14
                        color: UM.Theme.getColor("text")
                        Layout.preferredWidth: 80
                    }

                    ProgressBar {
                        id: progressBar
                        Layout.fillWidth: true
                        from: 0
                        to: 100
                        value: outputDevice ? outputDevice.printProgress : 0
                        
                        background: Rectangle {
                            implicitHeight: 24
                            color: "#e0e0e0"
                            radius: 4
                        }
                        
                        contentItem: Item {
                            Rectangle {
                                width: progressBar.visualPosition * parent.width
                                height: parent.height
                                radius: 4
                                color: "#4CAF50"
                            }
                        }
                    }

                    Label {
                        text: (outputDevice ? outputDevice.printProgress : 0) + "%"
                        font.pixelSize: 14
                        font.bold: true
                        color: UM.Theme.getColor("text")
                        Layout.preferredWidth: 50
                        horizontalAlignment: Text.AlignRight
                    }
                }

                // Separator
                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: "#cccccc"
                }

                // Control Buttons
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    Button {
                        text: "Refresh"
                        Layout.preferredWidth: 100
                        Layout.preferredHeight: 36
                        
                        background: Rectangle {
                            color: parent.hovered ? "#1565C0" : "#1976D2"
                            radius: 4
                        }
                        
                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 13
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        
                        onClicked: {
                            if (outputDevice) {
                                outputDevice.refreshStatus()
                            }
                        }
                    }

                    Button {
                        text: "Connect"
                        Layout.preferredWidth: 90
                        Layout.preferredHeight: 36
                        visible: outputDevice && !outputDevice.isVoxePrintConnected
                        
                        background: Rectangle {
                            color: parent.hovered ? "#388E3C" : "#4CAF50"
                            radius: 4
                        }
                        
                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 13
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        
                        onClicked: {
                            if (outputDevice) {
                                outputDevice.connectToPrinter()
                            }
                        }
                    }

                    Item { Layout.fillWidth: true }

                    Button {
                        text: "Pause"
                        Layout.preferredWidth: 90
                        Layout.preferredHeight: 36
                        
                        background: Rectangle {
                            color: parent.hovered ? "#F57C00" : "#FF9800"
                            radius: 4
                        }
                        
                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 13
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        
                        onClicked: {
                            if (outputDevice) {
                                outputDevice.pausePrint()
                            }
                        }
                    }

                    Button {
                        text: "Resume"
                        Layout.preferredWidth: 90
                        Layout.preferredHeight: 36
                        
                        background: Rectangle {
                            color: parent.hovered ? "#388E3C" : "#4CAF50"
                            radius: 4
                        }
                        
                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 13
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        
                        onClicked: {
                            if (outputDevice) {
                                outputDevice.resumePrint()
                            }
                        }
                    }

                    Button {
                        text: "Stop"
                        Layout.preferredWidth: 90
                        Layout.preferredHeight: 36
                        
                        background: Rectangle {
                            color: parent.hovered ? "#C62828" : "#D32F2F"
                            radius: 4
                        }
                        
                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 13
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        
                        onClicked: {
                            if (outputDevice) {
                                outputDevice.cancelPrint()
                            }
                        }
                    }
                }

                // Separator
                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: "#cccccc"
                }

                // Power Control Section (Home Assistant)
                Label {
                    text: "Power Control (Home Assistant)"
                    font.pixelSize: 16
                    font.bold: true
                    color: UM.Theme.getColor("text")
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    Button {
                        text: "Turn Printer ON"
                        Layout.preferredWidth: 140
                        Layout.preferredHeight: 36
                        
                        background: Rectangle {
                            color: parent.hovered ? "#388E3C" : "#4CAF50"
                            radius: 4
                        }
                        
                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 13
                            font.bold: true
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        
                        onClicked: {
                            if (outputDevice) {
                                outputDevice.turnPrinterOn()
                            }
                        }
                    }

                    Button {
                        text: "Turn Printer OFF"
                        Layout.preferredWidth: 140
                        Layout.preferredHeight: 36
                        
                        background: Rectangle {
                            color: parent.hovered ? "#C62828" : "#D32F2F"
                            radius: 4
                        }
                        
                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 13
                            font.bold: true
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        
                        onClicked: {
                            if (outputDevice) {
                                outputDevice.turnPrinterOff()
                            }
                        }
                    }

                    Item { Layout.fillWidth: true }
                }

                // Info text
                Label {
                    text: "Configure IP address in Extensions → VoxePrint → Configure"
                    font.pixelSize: 11
                    font.italic: true
                    color: UM.Theme.getColor("text_inactive")
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                }
            }
        }
        
        // Auto-refresh timer - always runs to maintain connection
        Timer {
            interval: 15000
            running: true
            repeat: true
            onTriggered: {
                if (outputDevice) {
                    outputDevice.refreshStatus()
                }
            }
        }
        
        // Initial refresh on load
        Component.onCompleted: {
            if (outputDevice) {
                outputDevice.refreshStatus()
            }
        }
    }
}
