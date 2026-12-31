import AppKit

let args = CommandLine.arguments
let path = URL(fileURLWithPath: args[1]).path
let icon = NSWorkspace.shared.icon(forFile: path)
var rect = NSRect(x: 0, y: 0, width: 1024, height: 1024)
let image = icon.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
let png = NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:])!
try png.write(to: URL(fileURLWithPath: args[2]))