import Cocoa
import FlutterMacOS

class MainFlutterWindow: NSWindow {
  override func awakeFromNib() {
    let flutterViewController = FlutterViewController()
    var windowFrame = self.frame
    // TYD programının pencere başlığı ve boyutu: --baslik= --genislik= --yukseklik=
    var title = "TYD programı"
    for arg in CommandLine.arguments {
      if arg.hasPrefix("--baslik=") {
        title = String(arg.dropFirst(9))
      } else if arg.hasPrefix("--genislik="), let v = Double(arg.dropFirst(11)), v >= 120, v <= 8000 {
        windowFrame.size.width = v
      } else if arg.hasPrefix("--yukseklik="), let v = Double(arg.dropFirst(12)), v >= 120, v <= 8000 {
        windowFrame.size.height = v
      }
    }
    self.title = title
    self.contentViewController = flutterViewController
    self.setFrame(windowFrame, display: true)

    RegisterGeneratedPlugins(registry: flutterViewController)

    super.awakeFromNib()
  }
}
