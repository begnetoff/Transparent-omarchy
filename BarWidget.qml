import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "biba.terminal-glass"
  implicitWidth: widgetButton.implicitWidth
  implicitHeight: widgetButton.implicitHeight

  property bool popupOpen: false
  property bool hasGlass: false
  property bool previewStarted: false
  property int transparency: 50
  property int savedTransparency: 50
  property string blurMode: "system"
  property string savedMode: "system"
  property string notice: ""
  property string action: ""
  property string pendingAction: ""
  readonly property bool busy: action === "read" || action === "save" || action === "revert"
    || pendingAction === "save" || pendingAction === "revert"
  readonly property bool dirty: transparency !== savedTransparency || blurMode !== savedMode
  readonly property string script: Qt.resolvedUrl("settings.py").toString().replace(/^file:\/\//, "")

  Component.onDestruction: {
    if (previewStarted && action !== "save")
      Quickshell.execDetached(["python3", decodeURIComponent(script), "revert"])
  }

  function start(nextAction) {
    if (worker.running) {
      pendingAction = nextAction
      return
    }
    action = nextAction
    worker.command = ["python3", decodeURIComponent(script), nextAction, blurMode, String(100 - transparency)]
    worker.running = true
  }

  function edit() {
    notice = ""
    previewStarted = true
    if (!debounce.running)
      debounce.start()
  }

  function close() {
    if (!popupOpen)
      return
    popupOpen = false
    debounce.stop()
    if (previewStarted && action !== "save" && pendingAction !== "save")
      start("revert")
  }

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  Timer {
    id: debounce
    interval: 100
    onTriggered: root.start("preview")
  }

  Process {
    id: worker
    stdout: StdioCollector { id: output; waitForEnd: true }
    stderr: StdioCollector { id: errors; waitForEnd: true }
    onExited: function(exitCode) {
      const finished = root.action
      root.action = ""
      if (exitCode !== 0) {
        console.warn("Terminal Glass: " + errors.text.trim())
        root.notice = "applyError"
        if (finished === "save" && !root.popupOpen && root.previewStarted)
          root.pendingAction = "revert"
      } else if (finished === "read") {
        const settings = JSON.parse(output.text)
        root.hasGlass = settings.hasGlass
        root.savedMode = root.blurMode = settings.mode
        root.savedTransparency = root.transparency = 100 - settings.opacity
      } else if (finished === "save") {
        root.savedMode = root.blurMode
        root.savedTransparency = root.transparency
        root.previewStarted = false
        root.notice = "saved"
      } else if (finished === "revert") {
        root.previewStarted = false
      }
      const queued = root.pendingAction
      root.pendingAction = ""
      if (queued)
        Qt.callLater(root.start, queued)
    }
  }

  WidgetButton {
    id: widgetButton
    anchors.fill: parent
    bar: root.bar
    text: "󰝦"
    tooltipText: strings.t("title")
    onPressed: function(mouseButton) {
      if (mouseButton !== Qt.LeftButton)
        return
      if (root.popupOpen) {
        root.close()
      } else if (!root.busy) {
        root.notice = ""
        root.start("read")
        root.popupOpen = true
      }
    }
  }

  PopupCard {
    id: popup
    anchorItem: root
    owner: root
    bar: root.bar
    open: root.popupOpen
    contentWidth: popup.fittedContentWidth(Style.space(320))
    contentHeight: popup.fittedContentHeight(content.implicitHeight)

    component Label: Text {
      textFormat: Text.PlainText
      color: Commons.Color.popups.text
      font.family: Style.font.family
      font.pixelSize: Style.font.body
    }

    Column {
      id: content
      width: parent.width
      spacing: Style.spacing.sm

      Label {
        text: strings.t("title")
        font.pixelSize: Style.font.subtitle
        font.bold: true
      }

      Item {
        width: parent.width
        implicitHeight: alphaLabel.implicitHeight
        Label { id: alphaLabel; text: strings.t("transparency") }
        Label {
          anchors.right: parent.right
          text: Commons.I18n.formatNumber(root.transparency) + "%"
        }
      }

      PanelSlider {
        width: parent.width
        bar: root.bar
        minimum: 0
        maximum: 100
        integer: true
        step: 5
        value: root.transparency
        enabled: !root.busy
        onMoved: function(value) {
          root.transparency = value
          root.edit()
        }
      }

      Label { text: strings.t("blur") }
      Row {
        id: modes
        width: parent.width
        spacing: Style.spacing.xs
        Repeater {
          id: choices
          model: root.hasGlass ? ["clear", "soft", "strong", "system"] : ["clear", "system"]
          Button {
            required property string modelData
            width: (modes.width - modes.spacing * (choices.count - 1)) / Math.max(1, choices.count)
            text: strings.t(modelData)
            selected: root.blurMode === modelData
            bordered: true
            focusable: true
            enabled: !root.busy
            horizontalPadding: Style.space(4)
            onClicked: {
              root.blurMode = modelData
              root.edit()
            }
          }
        }
      }

      Item {
        width: parent.width
        implicitHeight: saveButton.implicitHeight
        Label {
          width: Math.max(0, parent.width - saveButton.width - Style.spacing.sm)
          anchors.verticalCenter: parent.verticalCenter
          elide: Text.ElideRight
          text: root.notice ? strings.t(root.notice) : ""
        }
        Button {
          id: saveButton
          anchors.right: parent.right
          text: strings.t("save")
          iconText: "󰆓"
          bordered: true
          active: enabled
          focusable: true
          enabled: root.dirty && !root.busy && root.pendingAction !== "save"
          opacity: enabled ? 1 : 0.55
          onClicked: {
            debounce.stop()
            root.start("save")
          }
        }
      }
    }
  }
}
