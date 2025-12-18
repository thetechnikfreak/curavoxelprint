// Copyright (c) 2024 VoxePrint
// VoxePrint Settings Dialog

import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

import UM 1.5 as UM

Window {
    id: settingsDialog
    title: "VoxePrint Settings"
    
    width: 500
    height: 480
    
    minimumWidth: 480
    minimumHeight: 460
    
    modality: Qt.ApplicationModal
    flags: Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint | Qt.WindowCloseButtonHint

    color: UM.Theme.getColor("main_background")

    property var manager: null

    ScrollView {
        anchors.fill: parent
        anchors.margins: 20
        clip: true

        ColumnLayout {
            width: parent.parent.width - 40
            spacing: 15

            // Title
            Label {
                text: "VoxePrint Settings"
                font.pixelSize: 18
                font.bold: true
                color: UM.Theme.getColor("text")
                Layout.fillWidth: true
            }

            // Printer Section
            Rectangle {
                Layout.fillWidth: true
                height: printerSection.height + 20
                color: UM.Theme.getColor("secondary")
                radius: 6

                ColumnLayout {
                    id: printerSection
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 10
                    spacing: 10

                    Label {
                        text: "Printer Connection"
                        font.pixelSize: 14
                        font.bold: true
                        color: UM.Theme.getColor("text")
                    }

                    GridLayout {
                        columns: 2
                        columnSpacing: 15
                        rowSpacing: 10
                        Layout.fillWidth: true

                        Label {
                            text: "IP Address:"
                            font.pixelSize: 13
                            color: UM.Theme.getColor("text")
                        }

                        TextField {
                            id: ipAddressField
                            Layout.fillWidth: true
                            placeholderText: "e.g. 192.168.1.100"
                            text: manager ? manager.printerAddress : ""
                            font.pixelSize: 13
                            color: "black"
                            selectByMouse: true
                            
                            background: Rectangle {
                                color: "white"
                                border.color: ipAddressField.activeFocus ? "#1976D2" : "#cccccc"
                                border.width: 1
                                radius: 4
                            }
                        }

                        Label {
                            text: "Port:"
                            font.pixelSize: 13
                            color: UM.Theme.getColor("text")
                        }

                        TextField {
                            id: portField
                            Layout.preferredWidth: 100
                            placeholderText: "8899"
                            text: manager ? manager.printerPort.toString() : "8899"
                            font.pixelSize: 13
                            color: "black"
                            selectByMouse: true
                            validator: IntValidator { bottom: 1; top: 65535 }
                            
                            background: Rectangle {
                                color: "white"
                                border.color: portField.activeFocus ? "#1976D2" : "#cccccc"
                                border.width: 1
                                radius: 4
                            }
                        }

                        Label {
                            text: "Auto-start print:"
                            font.pixelSize: 13
                            color: UM.Theme.getColor("text")
                        }

                        CheckBox {
                            id: autoStartCheck
                            checked: manager ? manager.autoStart : true
                            
                            indicator: Rectangle {
                                implicitWidth: 20
                                implicitHeight: 20
                                radius: 3
                                color: autoStartCheck.checked ? "#1976D2" : "white"
                                border.color: "#cccccc"

                                Text {
                                    text: "✓"
                                    color: "white"
                                    font.pixelSize: 14
                                    anchors.centerIn: parent
                                    visible: autoStartCheck.checked
                                }
                            }
                        }
                    }
                }
            }

            // Home Assistant Section
            Rectangle {
                Layout.fillWidth: true
                height: haSection.height + 20
                color: UM.Theme.getColor("secondary")
                radius: 6

                ColumnLayout {
                    id: haSection
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 10
                    spacing: 10

                    Label {
                        text: "Home Assistant (Smart Socket)"
                        font.pixelSize: 14
                        font.bold: true
                        color: UM.Theme.getColor("text")
                    }

                    Label {
                        text: "Control printer power via Home Assistant smart switch"
                        font.pixelSize: 11
                        color: UM.Theme.getColor("text_inactive")
                    }

                    GridLayout {
                        columns: 2
                        columnSpacing: 15
                        rowSpacing: 10
                        Layout.fillWidth: true

                        Label {
                            text: "HA URL:"
                            font.pixelSize: 13
                            color: UM.Theme.getColor("text")
                        }

                        TextField {
                            id: haUrlField
                            Layout.fillWidth: true
                            placeholderText: "http://homeassistant.local:8123"
                            text: manager ? manager.haUrl : ""
                            font.pixelSize: 13
                            color: "black"
                            selectByMouse: true
                            
                            background: Rectangle {
                                color: "white"
                                border.color: haUrlField.activeFocus ? "#1976D2" : "#cccccc"
                                border.width: 1
                                radius: 4
                            }
                        }

                        Label {
                            text: "Access Token:"
                            font.pixelSize: 13
                            color: UM.Theme.getColor("text")
                        }

                        TextField {
                            id: haTokenField
                            Layout.fillWidth: true
                            placeholderText: "Long-lived access token"
                            text: manager ? manager.haToken : ""
                            font.pixelSize: 13
                            color: "black"
                            echoMode: TextInput.Password
                            selectByMouse: true
                            
                            background: Rectangle {
                                color: "white"
                                border.color: haTokenField.activeFocus ? "#1976D2" : "#cccccc"
                                border.width: 1
                                radius: 4
                            }
                        }

                        Label {
                            text: "Entity ID:"
                            font.pixelSize: 13
                            color: UM.Theme.getColor("text")
                        }

                        TextField {
                            id: haEntityField
                            Layout.fillWidth: true
                            placeholderText: "switch.printer_socket"
                            text: manager ? manager.haEntity : ""
                            font.pixelSize: 13
                            color: "black"
                            selectByMouse: true
                            
                            background: Rectangle {
                                color: "white"
                                border.color: haEntityField.activeFocus ? "#1976D2" : "#cccccc"
                                border.width: 1
                                radius: 4
                            }
                        }
                    }

                    // Power Control Buttons
                    RowLayout {
                        spacing: 10

                        Button {
                            text: "Turn ON"
                            Layout.preferredWidth: 100
                            
                            background: Rectangle {
                                color: parent.hovered ? "#388E3C" : "#4CAF50"
                                radius: 4
                            }
                            
                            contentItem: Text {
                                text: parent.text
                                font.pixelSize: 12
                                font.bold: true
                                color: "white"
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                            
                            onClicked: {
                                if (manager) {
                                    // Save settings first
                                    manager.setHaUrl(haUrlField.text)
                                    manager.setHaToken(haTokenField.text)
                                    manager.setHaEntity(haEntityField.text)
                                    manager.turnPrinterOn()
                                }
                            }
                        }

                        Button {
                            text: "Turn OFF"
                            Layout.preferredWidth: 100
                            
                            background: Rectangle {
                                color: parent.hovered ? "#D32F2F" : "#F44336"
                                radius: 4
                            }
                            
                            contentItem: Text {
                                text: parent.text
                                font.pixelSize: 12
                                font.bold: true
                                color: "white"
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                            
                            onClicked: {
                                if (manager) {
                                    // Save settings first
                                    manager.setHaUrl(haUrlField.text)
                                    manager.setHaToken(haTokenField.text)
                                    manager.setHaEntity(haEntityField.text)
                                    manager.turnPrinterOff()
                                }
                            }
                        }
                    }
                }
            }

            Item { Layout.fillHeight: true; Layout.minimumHeight: 10 }

            // Buttons
            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                Button {
                    text: "Test Printer"
                    Layout.preferredWidth: 100
                    
                    background: Rectangle {
                        color: parent.hovered ? "#e0e0e0" : "#f0f0f0"
                        border.color: "#cccccc"
                        border.width: 1
                        radius: 4
                    }
                    
                    contentItem: Text {
                        text: parent.text
                        font.pixelSize: 13
                        color: "black"
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    
                    onClicked: {
                        if (manager) {
                            manager.setPrinterAddress(ipAddressField.text)
                            manager.setPrinterPort(parseInt(portField.text) || 8899)
                            manager.testConnection()
                        }
                    }
                }

                Item { Layout.fillWidth: true }

                Button {
                    text: "Cancel"
                    Layout.preferredWidth: 80
                    
                    background: Rectangle {
                        color: parent.hovered ? "#e0e0e0" : "#f0f0f0"
                        border.color: "#cccccc"
                        border.width: 1
                        radius: 4
                    }
                    
                    contentItem: Text {
                        text: parent.text
                        font.pixelSize: 13
                        color: "black"
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    
                    onClicked: settingsDialog.close()
                }

                Button {
                    text: "Save"
                    Layout.preferredWidth: 80
                    
                    background: Rectangle {
                        color: parent.hovered ? "#1565C0" : "#1976D2"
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
                        if (manager) {
                            manager.saveAllSettingsAndConnect(
                                ipAddressField.text,
                                parseInt(portField.text) || 8899,
                                autoStartCheck.checked,
                                haUrlField.text,
                                haTokenField.text,
                                haEntityField.text
                            )
                        }
                        settingsDialog.close()
                    }
                }
            }
        }
    }
}
