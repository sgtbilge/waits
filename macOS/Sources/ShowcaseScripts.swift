import Foundation

struct ShowcaseScript: Identifiable {
    let id: String
    let title: String
    let subtitle: String
    let lines: [String]
    var isInteractive: Bool = false
    var lineDelayMs: UInt64 = 75
}

struct ShowcaseCategory: Identifiable {
    let id: String
    let title: String
    let systemImage: String
    let scripts: [ShowcaseScript]
}

extension EmulatorSystem {
    var scriptCategories: [ShowcaseCategory] {
        Self.waitsCategories
    }

    private static let waitsCategories: [ShowcaseCategory] = [
        ShowcaseCategory(
            id: "waits-ccrma",
            title: "CCRMA Computer Music & Audio",
            systemImage: "music.note",
            scripts: [
                ShowcaseScript(
                    id: "waits-fmbell",
                    title: "Chowning FM Bell (SCORE FMBELL)",
                    subtitle: "Dynamic FM synthesis (STAN-M-1), Bessel spectrum & WAV play",
                    lines: ["SCORE FMBELL", "INS", "SPECTRUM", "WAVE", "PLAY", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-turena",
                    title: "Chowning Turenas Spatial FM",
                    subtitle: "Quadraphonic trajectory, Bessel sidebands & stereo FM reverb",
                    lines: ["SCORE TURENA", "SPATIAL", "SPECTRUM", "PLAY", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-stria",
                    title: "Chowning Stria Golden-Ratio FM",
                    subtitle: "Golden-mean (1.618) inharmonic FM synthesis & WAV audio",
                    lines: ["SCORE STRIA", "SPECTRUM", "WAVE", "PLAY", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-brass",
                    title: "Chowning FM Brass (SCORE BRASS)",
                    subtitle: "Time-varying modulation index brass envelope",
                    lines: ["SCORE BRASS", "INS BRASS", "WAVE", "PLAY", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-choral",
                    title: "CCRMA Choral Formant FM",
                    subtitle: "Vocal-formant FM synthesis & WAV render",
                    lines: ["SCORE CHORAL", "COMPILE", "PLAY", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-musv",
                    title: "Max Mathews MUSIC V Study",
                    subtitle: "Additive/FM study in classic MUSIC V syntax",
                    lines: ["SCORE MUSV", "WAVE", "PLAY", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-sculpt",
                    title: "Live FM Bell Parameter Sculpting",
                    subtitle: "Tune c:m ratio, peak index I=12, reverb & audition",
                    lines: [
                        "SCORE FMBELL",
                        "SET MOD 2.756",
                        "SET PEAK 12",
                        "SET REVERB 0.45",
                        "SPECTRUM",
                        "PLAY",
                        "BYE",
                    ]
                ),
                ShowcaseScript(
                    id: "waits-sambox-stria",
                    title: "Samson Box 256-Gen (STRIA)",
                    subtitle: "Systems Concepts Digital Synthesizer allocation & DAC",
                    lines: ["SAMBOX", "STATUS", "LOAD STRIA", "ALLOC 128 64", "PATCH", "DAC", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-sambox-turena",
                    title: "Samson Box Patch (TURENA)",
                    subtitle: "Load TURENA microcode onto Samson Box & play DAC",
                    lines: ["SAMBOX", "LOAD TURENA", "PATCH", "DAC", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-cond-choral",
                    title: "Radio Baton Conductor (CHORAL)",
                    subtitle: "Max Mathews antenna plate steering & expressive perform",
                    lines: ["CONDUCTOR CHORAL", "BATON 0.6 0.4", "RUBATO 0.55", "SHOW", "PERFORM", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-cond-brass",
                    title: "Radio Baton Dramatic Brass",
                    subtitle: "Drive dynamics, brightness & tempo via baton X/Y",
                    lines: ["CONDUCTOR BRASS", "BATON 0.8 -0.3", "DYN 1.4", "BRIGHT 1.5", "SHOW", "PERFORM", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-fmplot",
                    title: "SAIL FM Phase Plot (FMPLOT.SAI)",
                    subtitle: "John Chowning's [MUS,JC] SAIL FM sideband waveform plot",
                    lines: ["SAIL FMPLOT.SAI[MUS,JC]"]
                ),
            ]
        ),
        ShowcaseCategory(
            id: "waits-lisp",
            title: "Stanford LISP 1.6 (McCarthy)",
            systemImage: "function",
            scripts: [
                ShowcaseScript(
                    id: "waits-lisp-diff",
                    title: "Symbolic Differentiation (DIFF.LSP)",
                    subtitle: "Run DIFF.LSP[1,JMC] from John McCarthy's directory",
                    lines: ["LISP DIFF.LSP[1,JMC]"]
                ),
                ShowcaseScript(
                    id: "waits-lisp-eval",
                    title: "Meta-Circular LISP Eval (EVAL.LSP)",
                    subtitle: "McCarthy's self-evaluating LISP interpreter in LISP 1.6",
                    lines: ["LISP EVAL.LSP[1,JMC]"]
                ),
                ShowcaseScript(
                    id: "waits-lisp-mc91",
                    title: "McCarthy 91 Function (MC91.LSP)",
                    subtitle: "Nested recursion verification classic",
                    lines: ["LISP MC91.LSP[1,JMC]"]
                ),
                ShowcaseScript(
                    id: "waits-lisp-hanoi",
                    title: "Towers of Hanoi (HANOI.LSP[1,3])",
                    subtitle: "Recursive LISP 1.6 disk-move solver",
                    lines: ["LISP HANOI.LSP[1,3]"]
                ),
                ShowcaseScript(
                    id: "waits-lisp-live",
                    title: "Live LISP 1.6 DEFUN / MAPCAR / ASSOC",
                    subtitle: "Define FACT, map over 1..8, and query SAIL assoc list",
                    lines: [
                        "LISP",
                        "(DE FACT (N) (COND ((ZEROP N) 1) (T (TIMES N (FACT (SUB1 N))))))",
                        "(MAPCAR 'FACT '(1 2 3 4 5 6 7 8))",
                        "(ASSOC 'CHOWNING '((MCCARTHY . LISP) (CHOWNING . FM) (TESLER . PUB)))",
                        "EXIT",
                    ]
                ),
                ShowcaseScript(
                    id: "waits-lisp-repl",
                    title: "Launch Interactive LISP 1.6 REPL",
                    subtitle: "Drop straight into Stanford LISP 1.6 '* ' prompt",
                    lines: ["LISP"],
                    isInteractive: true
                ),
            ]
        ),
        ShowcaseCategory(
            id: "waits-sail",
            title: "SAIL Language & LEAP Triples",
            systemImage: "chevron.left.forwardslash.chevron.right",
            scripts: [
                ShowcaseScript(
                    id: "waits-sail-leap",
                    title: "SAIL LEAP Associative Triples",
                    subtitle: "ITEM / MAKE / FOREACH semantic net query (LEAP.SAI[1,JMC])",
                    lines: ["SAIL LEAP.SAI[1,JMC]"]
                ),
                ShowcaseScript(
                    id: "waits-sail-sieve",
                    title: "SAIL Sieve of Eratosthenes",
                    subtitle: "Prime sieve using SAIL ← assignment & arrays (SIEVE.SAI[1,3])",
                    lines: ["SAIL SIEVE.SAI[1,3]"]
                ),
                ShowcaseScript(
                    id: "waits-sail-type-leap",
                    title: "Inspect LEAP.SAI Source Code",
                    subtitle: "View SAIL Unicode glyphs (←, ∀, ∈) in McCarthy's source",
                    lines: ["TYPE LEAP.SAI[1,JMC]"]
                ),
                ShowcaseScript(
                    id: "waits-sail-type-sieve",
                    title: "Inspect SIEVE.SAI Source Code",
                    subtitle: "View SAIL prime sieve source from [1,3]",
                    lines: ["TYPE SIEVE.SAI[1,3]"]
                ),
                ShowcaseScript(
                    id: "waits-sail-repl",
                    title: "Launch Interactive SAIL REPL",
                    subtitle: "Enter SAIL BEGIN...END; blocks or filenames interactively",
                    lines: ["SAIL"],
                    isInteractive: true
                ),
            ]
        ),
        ShowcaseCategory(
            id: "waits-pub-e",
            title: "PUB Formatter & E Editor",
            systemImage: "doc.richtext",
            scripts: [
                ShowcaseScript(
                    id: "waits-pub-stanm1",
                    title: "PUB Format STAN-M-1 (Chowning FM)",
                    subtitle: "Larry Tesler's PUB compiler on Chowning's FM paper",
                    lines: ["PUB STANM1.PUB[DOC,MUS]"]
                ),
                ShowcaseScript(
                    id: "waits-pub-aim205",
                    title: "PUB Format AIM-205 (SAIL Manual)",
                    subtitle: "Compile Stanford AI Memo 205 document source",
                    lines: ["PUB AIM205.PUB[AIM,DOC]"]
                ),
                ShowcaseScript(
                    id: "waits-pub-memo",
                    title: "PUB Format Local MEMO.PUB",
                    subtitle: "Format [1,STU] Two Coasts researcher memo",
                    lines: ["PUB MEMO.PUB"]
                ),
                ShowcaseScript(
                    id: "waits-e-walk",
                    title: "E Display Editor Walkthrough",
                    subtitle: "Open NOTES.TXT, page forward/back, search 'WAITS', quit",
                    lines: ["E NOTES.TXT", "P", "N", "B", "F WAITS", "Q"]
                ),
                ShowcaseScript(
                    id: "waits-e-open",
                    title: "Open NOTES.TXT in E Editor",
                    subtitle: "Launch E display editor interactively on NOTES.TXT",
                    lines: ["E NOTES.TXT"],
                    isInteractive: true
                ),
            ]
        ),
        ShowcaseCategory(
            id: "waits-ballots",
            title: "BALLOTS Library & Tech Reports",
            systemImage: "books.vertical",
            scripts: [
                ShowcaseScript(
                    id: "waits-ballots-jc",
                    title: "BALLOTS Chowning Search",
                    subtitle: "Stanford IBM 360/67 catalog lookup for Chowning",
                    lines: ["BALLOTS", "FIN PN CHOWNING", "DIS FULL 1", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-ballots-marc",
                    title: "BALLOTS Computer Music + MARC",
                    subtitle: "Subject search, brief list & full MARC tag dump",
                    lines: ["BALLOTS", "FIN SU COMPUTER MUSIC", "DIS BRIEF ALL", "DIS MARC 1", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-ballots-jmc",
                    title: "BALLOTS McCarthy Search",
                    subtitle: "Query Stanford library holdings for John McCarthy",
                    lines: ["BALLOTS", "FIN PN MCCARTHY", "DIS FULL 1", "BYE"]
                ),
                ShowcaseScript(
                    id: "waits-read-stanm1",
                    title: "READ STAN-M-1 (FM Synthesis)",
                    subtitle: "Chowning 1973 synthesis of complex audio spectra",
                    lines: ["READ STAN-M-1"]
                ),
                ShowcaseScript(
                    id: "waits-read-stanm51",
                    title: "READ STAN-M-51 (Radio Baton)",
                    subtitle: "Max Mathews & Boie conductor hardware memo",
                    lines: ["READ STAN-M-51"]
                ),
                ShowcaseScript(
                    id: "waits-read-aim1",
                    title: "READ AIM-1 (Stanford AI Lab)",
                    subtitle: "Founding 1963 Stanford Artificial Intelligence memo",
                    lines: ["READ AIM-1"]
                ),
                ShowcaseScript(
                    id: "waits-read-aim84",
                    title: "READ AIM-84 (SAIL Language)",
                    subtitle: "Swinehart & Sproull SAIL manual",
                    lines: ["READ AIM-84"]
                ),
                ShowcaseScript(
                    id: "waits-read-aim205",
                    title: "READ AIM-205 (WAITS & E)",
                    subtitle: "SAIL time-sharing & display editor overview",
                    lines: ["READ AIM-205"]
                ),
                ShowcaseScript(
                    id: "waits-read-aim289",
                    title: "READ AIM-289 (Samson Box)",
                    subtitle: "Systems Concepts Digital Synthesizer architecture",
                    lines: ["READ AIM-289"]
                ),
            ]
        ),
        ShowcaseCategory(
            id: "waits-culture",
            title: "SAIL Culture, Files & Mail",
            systemImage: "person.3",
            scripts: [
                ShowcaseScript(
                    id: "waits-who",
                    title: "3 AM AI Lab Roll Call (WHO / FINGER)",
                    subtitle: "Inspect online Data Disc terminals, JC, JMC & KL10 stats",
                    lines: ["WHO", "FINGER JC", "FINGER JMC", "SYSTAT"]
                ),
                ShowcaseScript(
                    id: "waits-pony",
                    title: "Prancing Pony Vending Ledger",
                    subtitle: "Inspect menu, buy yogurt & Coke on credit, check tab",
                    lines: ["PONY", "PONY BUY YOGURT", "PONY BUY COKE", "PONY"]
                ),
                ShowcaseScript(
                    id: "waits-mail-jc",
                    title: "Send Mail to JC & Read FM Reply",
                    subtitle: "Compose message to John Chowning and check inbox",
                    lines: [
                        "SEND JC",
                        "FM Synthesis Question",
                        "What c:m ratio gives the cleanest bell inharmonicity?",
                        ".",
                        "MAIL",
                    ]
                ),
                ShowcaseScript(
                    id: "waits-sailchars",
                    title: "Full 7-Bit SAIL Character Table",
                    subtitle: "Display Stanford AI Lab special mathematical glyphs",
                    lines: ["SAILCHARS"]
                ),
                ShowcaseScript(
                    id: "waits-news",
                    title: "SAIL / CCRMA News & Fortune",
                    subtitle: "Lab announcements and AI Lab fortune cookie",
                    lines: ["NEWS", "FORTUNE"]
                ),
                ShowcaseScript(
                    id: "waits-dirs",
                    title: "Browse SAIL PPN Directories",
                    subtitle: "List [1,STU], [1,JMC], [MUS,JC], and [DOC,MUS]",
                    lines: ["DIR", "DIR [1,JMC]", "DIR [MUS,JC]", "DIR [DOC,MUS]"]
                ),
                ShowcaseScript(
                    id: "waits-do-tour",
                    title: "Execute Batch Script (DO TOUR.DO)",
                    subtitle: "Run WAITS .DO command macro from [1,STU]",
                    lines: ["DO TOUR.DO"]
                ),
            ]
        ),
        ShowcaseCategory(
            id: "waits-demos",
            title: "Classic SAIL Demos & Games",
            systemImage: "gamecontroller",
            scripts: [
                ShowcaseScript(
                    id: "waits-parry-demo",
                    title: "PARRY 1972 Scripted Interview",
                    subtitle: "Kenneth Colby's paranoid simulation + affect state",
                    lines: [
                        "PARRY",
                        "Hello, how are you feeling today?",
                        "Do you know anything about the Mafia?",
                        "STATUS",
                        "BYE",
                    ]
                ),
                ShowcaseScript(
                    id: "waits-advent-walk",
                    title: "Colossal Cave Opening Walkthrough",
                    subtitle: "Collect lamp & keys, unlock grate, light lamp inside cave",
                    lines: [
                        "ADVENT",
                        "E",
                        "GET LAMP",
                        "GET KEYS",
                        "W",
                        "S",
                        "S",
                        "S",
                        "UNLOCK GRATE",
                        "D",
                        "LIGHT LAMP",
                        "LOOK",
                    ],
                    isInteractive: true
                ),
                ShowcaseScript(
                    id: "waits-life-demo",
                    title: "Game of Life (GLIDER & PULSAR)",
                    subtitle: "Watch Conway patterns evolve on Data Disc grid",
                    lines: ["LIFE", "LOAD GLIDER", "STEP 4", "LOAD PULSAR", "STEP 2", "QUIT"]
                ),
                ShowcaseScript(
                    id: "waits-spacewar-demo",
                    title: "Spacewar! PDP-1/10 Demo Volley",
                    subtitle: "Thrust, fire torpedoes, hyperspace around central star",
                    lines: ["SPACEWAR", "TT", "RF", "LF", "H", "QUIT"]
                ),
                ShowcaseScript(
                    id: "waits-parry-play",
                    title: "Launch Interactive PARRY",
                    subtitle: "Interview Kenneth Colby's 1972 simulation live",
                    lines: ["PARRY"],
                    isInteractive: true
                ),
                ShowcaseScript(
                    id: "waits-advent-play",
                    title: "Launch Interactive ADVENT",
                    subtitle: "Explore Don Woods's SAIL Colossal Cave",
                    lines: ["ADVENT"],
                    isInteractive: true
                ),
                ShowcaseScript(
                    id: "waits-spacewar-play",
                    title: "Launch Interactive Spacewar!",
                    subtitle: "Pilot Needle vs AI Wedge step-by-step",
                    lines: ["SPACEWAR"],
                    isInteractive: true
                ),
                ShowcaseScript(
                    id: "waits-life-play",
                    title: "Launch Interactive Game of Life",
                    subtitle: "Step & load cellular automata patterns live",
                    lines: ["LIFE"],
                    isInteractive: true
                ),
            ]
        ),
    ]
}
