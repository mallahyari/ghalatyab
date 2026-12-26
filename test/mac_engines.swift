// Draws the test in Apple's engines: WebKit (Safari) and NSTextView (TextEdit, Notes, Mail).  swift mac_engines.swift DIR
import AppKit
import CoreText
import WebKit
let root = URL(fileURLWithPath: CommandLine.arguments[1]), out = root.appendingPathComponent("build")
func save(_ r: NSBitmapImageRep, _ n: String) { try! r.representation(using: .png, properties: [:])!.write(to: out.appendingPathComponent(n)); print(n) }
let app = NSApplication.shared; app.setActivationPolicy(.prohibited)
CTFontManagerRegisterFontsForURL(out.deletingLastPathComponent().appendingPathComponent("fonts/Ghalatyab-Regular.ttf") as CFURL, .process, nil)
let tv = NSTextView(frame: NSRect(x: 0, y: 0, width: 760, height: 420))
tv.appearance = NSAppearance(named: .aqua); tv.baseWritingDirection = .rightToLeft; tv.alignment = .right
let font = NSFont(name: "Ghalatyab-Regular", size: 26); print("font", font?.fontName ?? "MISSING")
tv.string = "من می روم خانه و او نمی خواهد بیاید.\nمن می‌روم خانه. کتاب‌ها و کتاب هادی، قدیمی روم، می ناب.\nکتاب ها و بچه هایشان آمدند؛ می آید و می خواند.\nعلي كتاب مي خواند. علی کتاب می‌خواند.\nمَن می رَوَم.\nسلام hello می روم world 123 می رفتیم."
tv.font = font; tv.checkTextInDocument(nil)
let w0 = NSWindow(contentRect: tv.frame, styleMask: [.borderless], backing: .buffered, defer: false); w0.contentView = tv
let r = tv.bitmapImageRepForCachingDisplay(in: tv.bounds)!; tv.cacheDisplay(in: tv.bounds, to: r); save(r, "textview.png")
class D: NSObject, WKNavigationDelegate {
  func webView(_ v: WKWebView, didFinish n: WKNavigation!) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { v.takeSnapshot(with: nil) { i, e in
      guard let i = i else { print("snapshot failed", e as Any); exit(1) }
      save(NSBitmapImageRep(data: i.tiffRepresentation!)!, CommandLine.arguments.count > 3 ? CommandLine.arguments[3] : "webkit.png"); exit(0) } }
  }
}
let d = D(), web = WKWebView(frame: NSRect(x: 0, y: 0, width: 800, height: 700)); web.navigationDelegate = d
let w1 = NSWindow(contentRect: web.frame, styleMask: [.borderless], backing: .buffered, defer: false); w1.contentView = web
web.loadFileURL(root.appendingPathComponent(CommandLine.arguments.count > 2 ? CommandLine.arguments[2] : "test/engines.html"), allowingReadAccessTo: root)
DispatchQueue.main.asyncAfter(deadline: .now() + 30) { print("timeout"); exit(1) }
app.run()
