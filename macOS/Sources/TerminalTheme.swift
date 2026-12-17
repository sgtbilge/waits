import SwiftUI

enum EmulatorSystem: String, CaseIterable, Identifiable {
    case waits = "waits"

    var id: String { rawValue }

    var displayName: String { "SU-AI WAITS 9.18" }

    var badgeText: String {
        "KL10 #1026 • DATA DISC / III • SAIL + CCRMA"
    }

    var subtitle: String {
        "WAITS • E Editor • LISP 1.6 • SAIL/LEAP • PUB • SCORE/MUS10 • SAMBOX • CONDUCTOR • BALLOTS"
    }

    var tourActions: [TourAction] {
        [
            TourAction(
                title: "Chowning FM Bell & Bessel Spectrum",
                subtitle: "Dynamic FM synthesis (STAN-M-1) & WAV playback",
                lines: ["SCORE FMBELL", "SPECTRUM", "WAVE", "PLAY", "BYE"]
            ),
            TourAction(
                title: "Chowning Turenas Spatial FM",
                subtitle: "Quadraphonic trajectory & stereo FM reverb",
                lines: ["SCORE TURENA", "SPATIAL", "PLAY", "BYE"]
            ),
            TourAction(
                title: "Max Mathews Radio Baton Conductor",
                subtitle: "Interactive antenna plate tempo & dynamic steering",
                lines: ["CONDUCTOR CHORAL", "BATON 0.6 0.4", "PERFORM", "BYE"]
            ),
            TourAction(
                title: "Samson Box 256-Generator Monitor",
                subtitle: "Systems Concepts Digital Synthesizer allocation & DAC",
                lines: ["SAMBOX", "STATUS", "LOAD STRIA", "DAC", "BYE"]
            ),
            TourAction(
                title: "Stanford LISP 1.6 Symbolic Diff",
                subtitle: "Run DIFF.LSP[1,JMC] from John McCarthy's directory",
                lines: ["LISP DIFF.LSP[1,JMC]"]
            ),
            TourAction(
                title: "SAIL Language & LEAP Triples",
                subtitle: "Associative triple query (ITEM / MAKE / FOREACH)",
                lines: ["SAIL LEAP.SAI[1,JMC]"]
            ),
            TourAction(
                title: "PUB Document Formatter (STAN-M-1)",
                subtitle: "Larry Tesler's PUB compiler on CCRMA technical report",
                lines: ["PUB STANM1.PUB[DOC,MUS]"]
            ),
            TourAction(
                title: "BALLOTS IBM 360/67 Library Gateway",
                subtitle: "Campus gateway to Stanford Libraries catalog",
                lines: ["BALLOTS", "FIN PN CHOWNING", "DIS FULL 1", "BYE"]
            ),
            TourAction(
                title: "PARRY 1972 Psychiatric Simulation",
                subtitle: "Kenneth Colby's classic SAIL paranoia model",
                lines: ["PARRY", "Do you know the Mafia?", "STATUS", "BYE"]
            ),
            TourAction(
                title: "WHO / FINGER JC / Prancing Pony",
                subtitle: "3 AM AI Lab terminal room & vending ledger",
                lines: ["WHO", "FINGER JC", "PONY"]
            ),
        ]
    }
}

struct TourAction: Identifiable {
    let id = UUID()
    let title: String
    let subtitle: String
    let lines: [String]
}

enum BaudRate: Int, CaseIterable, Identifiable {
    case instant = 0
    case baud1200 = 1200
    case baud300 = 300
    case baud110 = 110

    var id: Int { rawValue }

    var shortLabel: String {
        switch self {
        case .instant: return "INSTANT"
        case .baud1200: return "1200"
        case .baud300: return "300"
        case .baud110: return "110"
        }
    }

    var descriptionLabel: String {
        switch self {
        case .instant: return "INSTANT"
        case .baud1200: return "1200 BAUD (DATA DISC)"
        case .baud300: return "300 BAUD (MODEM)"
        case .baud110: return "110 BAUD (TTY 33)"
        }
    }

    var charInterval: TimeInterval {
        switch self {
        case .instant: return 0
        case .baud1200: return 1.0 / 120.0
        case .baud300: return 1.0 / 30.0
        case .baud110: return 1.0 / 10.0
        }
    }
}

enum TerminalTheme: String, CaseIterable, Identifiable {
    case dataDiscP4 = "datadisc"
    case iiiVector = "iii"
    case tektronix4010 = "tektronix"
    case amberCRT = "amber"
    case model33Teletype = "tty33"

    var id: String { rawValue }

    var displayName: String {
        switch self {
        case .dataDiscP4: return "Data Disc (P4)"
        case .iiiVector: return "III Vector (P31)"
        case .tektronix4010: return "Tektronix 4010"
        case .amberCRT: return "P3 Amber"
        case .model33Teletype: return "Model 33 TTY"
        }
    }

    var shortHardwareTag: String {
        switch self {
        case .dataDiscP4: return "SAIL DATA DISC • P4 WHITE"
        case .iiiVector: return "III VECTOR DISPLAY • P31 GREEN"
        case .tektronix4010: return "TEKTRONIX 4010 • STORAGE"
        case .amberCRT: return "DATAMEDIA CRT • P3 AMBER"
        case .model33Teletype: return "TELETYPE CORP. MODEL 33 ASR"
        }
    }

    var isPaperMode: Bool {
        self == .model33Teletype
    }

    var columns: Int {
        isPaperMode ? 72 : 84
    }

    var foregroundColor: Color {
        switch self {
        case .dataDiscP4: return Color(red: 0.89, green: 0.94, blue: 1.0)
        case .iiiVector: return Color(red: 0.30, green: 1.0, blue: 0.48)
        case .tektronix4010: return Color(red: 0.35, green: 1.0, blue: 0.85)
        case .amberCRT: return Color(red: 1.0, green: 0.72, blue: 0.16)
        case .model33Teletype: return Color(red: 0.13, green: 0.11, blue: 0.09)
        }
    }

    var screenBackground: Color {
        switch self {
        case .dataDiscP4: return Color(red: 0.038, green: 0.048, blue: 0.072)
        case .iiiVector: return Color(red: 0.014, green: 0.056, blue: 0.025)
        case .tektronix4010: return Color(red: 0.012, green: 0.075, blue: 0.060)
        case .amberCRT: return Color(red: 0.065, green: 0.032, blue: 0.008)
        case .model33Teletype: return Color(red: 0.945, green: 0.918, blue: 0.835)
        }
    }

    var outerChassisColor: Color {
        switch self {
        case .dataDiscP4: return Color(red: 0.15, green: 0.165, blue: 0.19)
        case .iiiVector: return Color(red: 0.16, green: 0.185, blue: 0.172)
        case .tektronix4010: return Color(red: 0.12, green: 0.18, blue: 0.19)
        case .amberCRT: return Color(red: 0.17, green: 0.145, blue: 0.125)
        case .model33Teletype: return Color(red: 0.35, green: 0.335, blue: 0.305)
        }
    }

    var innerBezelColor: Color {
        switch self {
        case .dataDiscP4: return Color(red: 0.08, green: 0.09, blue: 0.11)
        case .iiiVector: return Color(red: 0.08, green: 0.095, blue: 0.088)
        case .tektronix4010: return Color(red: 0.07, green: 0.10, blue: 0.11)
        case .amberCRT: return Color(red: 0.095, green: 0.080, blue: 0.070)
        case .model33Teletype: return Color(red: 0.22, green: 0.21, blue: 0.19)
        }
    }

    var ledAccentColor: Color {
        switch self {
        case .dataDiscP4: return Color(red: 0.56, green: 0.82, blue: 1.0)
        case .iiiVector: return Color(red: 0.28, green: 0.98, blue: 0.45)
        case .tektronix4010: return Color(red: 0.35, green: 0.98, blue: 0.85)
        case .amberCRT: return Color(red: 1.0, green: 0.68, blue: 0.15)
        case .model33Teletype: return Color(red: 0.95, green: 0.45, blue: 0.18)
        }
    }
}

struct CRTSettings {
    var scanlineIntensity: Double = 0.32
    var curvature: Double = 0.12
    var bloomIntensity: Double = 0.34
    var vignetteIntensity: Double = 0.34
    var flickerIntensity: Double = 0.06
    var fontSize: Double = 14.0
    var soundEnabled: Bool = true
    var autoDemoLogin: Bool = true
}
