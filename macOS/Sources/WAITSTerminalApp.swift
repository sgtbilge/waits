import AppKit
import SwiftUI

@main
struct WAITSTerminalApp: App {
    @StateObject private var session = PTYSession()
    @State private var selectedSystem: EmulatorSystem = .waits
    @AppStorage("waitsSelectedTheme") private var selectedTheme: TerminalTheme = .dataDiscP4
    @State private var selectedBaud: BaudRate = .instant
    @State private var settings = CRTSettings()
    @AppStorage("waitsTabAutocompleteEnabled") private var tabAutocompleteEnabled = false

    var body: some Scene {
        WindowGroup("WAITS Terminal — Stanford AI Lab (SU-AI) & CCRMA") {
            ContentView(
                session: session,
                selectedSystem: $selectedSystem,
                selectedTheme: $selectedTheme,
                selectedBaud: $selectedBaud,
                settings: $settings,
                tabAutocomplete: $tabAutocompleteEnabled
            )
            .frame(minWidth: 900, minHeight: 580)
            .preferredColorScheme(.dark)
            .onReceive(NotificationCenter.default.publisher(for: NSApplication.willTerminateNotification)) { _ in
                session.stop()
            }
        }
        .defaultSize(width: 1120, height: 780)
        .commands {
            CommandMenu("Terminal") {
                Button("Send CALL / BREAK (Ctrl-C)") {
                    session.sendBreak()
                }
                .keyboardShortcut(".", modifiers: .command)

                Button("Reconnect Session") {
                    session.start(
                        system: selectedSystem,
                        theme: selectedTheme,
                        baud: selectedBaud,
                        settings: settings,
                        tabAutocomplete: tabAutocompleteEnabled
                    )
                }
                .keyboardShortcut("r", modifiers: .command)

                Toggle("Tab Autocomplete", isOn: $tabAutocompleteEnabled)

                Button("Clear Screen") {
                    session.buffer.clear()
                }
                .keyboardShortcut("k", modifiers: .command)

                Divider()

                Button("Copy Transcript") {
                    let pb = NSPasteboard.general
                    pb.clearContents()
                    pb.setString(session.buffer.allText(), forType: .string)
                }
                .keyboardShortcut("c", modifiers: [.command, .shift])

                Divider()

                Menu("Display Theme") {
                    Button("Data Disc (P4 White)") { selectedTheme = .dataDiscP4 }
                        .keyboardShortcut("1", modifiers: .command)
                    Button("III Vector (P31 Green)") { selectedTheme = .iiiVector }
                        .keyboardShortcut("2", modifiers: .command)
                    Button("Tektronix 4010 Storage") { selectedTheme = .tektronix4010 }
                        .keyboardShortcut("3", modifiers: .command)
                    Button("P3 Amber Phosphor") { selectedTheme = .amberCRT }
                        .keyboardShortcut("4", modifiers: .command)
                    Button("Model 33 ASR Teletype") { selectedTheme = .model33Teletype }
                        .keyboardShortcut("5", modifiers: .command)
                }

                Menu("Baud Rate") {
                    ForEach(BaudRate.allCases) { baud in
                        Button(baud.descriptionLabel) {
                            selectedBaud = baud
                        }
                    }
                }

                Divider()

                Button("Increase Text Size") {
                    settings.fontSize = min(22, settings.fontSize + 1)
                }
                .keyboardShortcut("+", modifiers: .command)

                Button("Decrease Text Size") {
                    settings.fontSize = max(11, settings.fontSize - 1)
                }
                .keyboardShortcut("-", modifiers: .command)
            }

            CommandMenu("Scripts") {
                ForEach(selectedSystem.scriptCategories) { category in
                    Menu(category.title) {
                        ForEach(category.scripts) { script in
                            Button(script.isInteractive ? "\(script.title) [Interactive]" : script.title) {
                                session.runScript(script)
                            }
                        }
                    }
                }
            }
        }
    }
}
