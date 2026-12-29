import QtQuick 2.15

Rectangle {
    id: root
    width: 1366; height: 768
    color: config.background || "#111318"
    property color accent: config.accent || "#a8c7fa"
    property color ink: config.text || "#e2e2e9"
    property bool locked: true
    property var now: new Date()
    property var facts: ["Octopuses have three hearts.", "A day on Venus is longer than its year.",
                         "Sharks have been around longer than trees.", "The Linux mascot is a penguin named Tux."]
    property int fact: 0
    property string user: userModel.lastUser
    property int session: sessionModel.lastIndex

    function reveal() { locked = false; (user ? pass : name).forceActiveFocus() }
    function login() { msg.text = ""; sddm.login(user || name.text, pass.text, session) }

    Timer { interval: 1000; running: true; repeat: true; onTriggered: root.now = new Date() }
    Timer { interval: 12000; running: true; repeat: true; onTriggered: root.fact = (root.fact + 1) % root.facts.length }
    Connections {
        target: sddm
        function onLoginFailed() { msg.text = "Wrong password. Try again."; pass.text = "" }
    }
    Image { anchors.fill: parent; source: config.wallpaper || ""; fillMode: Image.PreserveAspectCrop }


    Item {
        id: lock
        width: root.width; height: root.height; focus: true
        y: root.locked ? 0 : -root.height
        Behavior on y { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
        Keys.onPressed: root.reveal()
        MouseArea { anchors.fill: parent; onClicked: root.reveal() }
        Column {
            anchors.horizontalCenter: parent.horizontalCenter; y: 60
            Text { text: Qt.formatTime(root.now, "HH:mm"); color: root.accent; font.pixelSize: 150; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: Qt.formatDate(root.now, "dddd, d MMMM"); color: root.ink; font.pixelSize: 24; anchors.horizontalCenter: parent.horizontalCenter }
        }
        Text { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 90; text: root.facts[root.fact]; color: root.ink; font.pixelSize: 20 }
    }

    Item {
        width: root.width; height: root.height
        y: root.locked ? root.height : 0
        Behavior on y { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
        Rectangle {
            anchors.centerIn: parent; width: 440; height: 420; radius: 48
            color: Qt.tint(root.color, Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.1))
            Column {
                anchors.centerIn: parent; spacing: 18; width: 360
                Text { text: root.user || "Sign in"; color: root.ink; font.pixelSize: 32; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
                Rectangle {
                    visible: !root.user; width: 360; height: 56; radius: 28; color: "transparent"; border.color: root.accent
                    Text { anchors.centerIn: parent; visible: !name.text; text: "Username"; color: "#8d919a"; font.pixelSize: 16 }
                    TextInput { id: name; anchors.fill: parent; anchors.margins: 16; color: root.ink; font.pixelSize: 18; onAccepted: pass.forceActiveFocus() }
                }
                Rectangle {
                    width: 360; height: 56; radius: 28; color: "transparent"; border.color: root.accent; border.width: 2
                    Text { anchors.centerIn: parent; visible: !pass.text; text: "Password"; color: "#8d919a"; font.pixelSize: 16 }
                    TextInput { id: pass; anchors.fill: parent; anchors.margins: 16; echoMode: TextInput.Password; color: root.ink; font.pixelSize: 18; clip: true
                        onAccepted: root.login()
                        Keys.onEscapePressed: { text = ""; root.locked = true; lock.forceActiveFocus() } }
                }
                Rectangle {
                    width: 360; height: 56; radius: 28; color: root.accent
                    Text { anchors.centerIn: parent; text: "Sign in"; color: "#10131a"; font.pixelSize: 18; font.bold: true }
                    MouseArea { anchors.fill: parent; onClicked: root.login() }
                }
                Text { id: msg; color: "#ffb4ab"; font.pixelSize: 15; anchors.horizontalCenter: parent.horizontalCenter }
                Flow {
                    width: 360; spacing: 8
                    Repeater { model: userModel
                        Text { text: model.name; color: root.accent; font.pixelSize: 16; padding: 6
                            MouseArea { anchors.fill: parent; onClicked: { root.user = model.name; pass.text = ""; pass.forceActiveFocus() } } } }
                    Text { text: "Not listed?"; color: root.accent; font.pixelSize: 16; padding: 6
                        MouseArea { anchors.fill: parent; onClicked: { root.user = ""; name.forceActiveFocus() } } }
                }
            }
        }
        Row {
            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 32; spacing: 10
            Repeater { model: sessionModel
                Rectangle { width: s.width + 32; height: 44; radius: 22; color: index === root.session ? root.accent : "#2b3240"
                    Text { id: s; anchors.centerIn: parent; text: model.name; color: index === root.session ? "#10131a" : root.ink }
                    MouseArea { anchors.fill: parent; onClicked: root.session = index } } }
        }
        Row {
            anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 32; spacing: 10
            Repeater { model: ["Sleep", "Restart", "Shut down"]
                Rectangle { width: 110; height: 44; radius: 22; color: "#2b3240"
                    Text { anchors.centerIn: parent; text: modelData; color: root.ink }
                    MouseArea { anchors.fill: parent; onClicked: index === 0 ? sddm.suspend() : index === 1 ? sddm.reboot() : sddm.powerOff() } } }
        }
    }
}
