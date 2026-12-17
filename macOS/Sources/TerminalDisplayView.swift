import SwiftUI

struct CRTGlassShape: Shape {
    var curvature: CGFloat

    func path(in rect: CGRect) -> Path {
        let bow = min(22.0, max(0.0, curvature * 42.0))
        let w = rect.width
        let h = rect.height
        let cornerInset = bow * 0.45
        if w < 20 || h < 20 {
            return Path(roundedRect: rect, cornerRadius: 16)
        }

        var path = Path()
        let topLeft = CGPoint(x: rect.minX + cornerInset, y: rect.minY + cornerInset)
        let topRight = CGPoint(x: rect.maxX - cornerInset, y: rect.minY + cornerInset)
        let bottomRight = CGPoint(x: rect.maxX - cornerInset, y: rect.maxY - cornerInset)
        let bottomLeft = CGPoint(x: rect.minX + cornerInset, y: rect.maxY - cornerInset)

        path.move(to: topLeft)
        path.addQuadCurve(to: topRight, control: CGPoint(x: rect.midX, y: rect.minY - bow * 0.35))
        path.addQuadCurve(to: bottomRight, control: CGPoint(x: rect.maxX + bow * 0.35, y: rect.midY))
        path.addQuadCurve(to: bottomLeft, control: CGPoint(x: rect.midX, y: rect.maxY + bow * 0.35))
        path.addQuadCurve(to: topLeft, control: CGPoint(x: rect.minX - bow * 0.35, y: rect.midY))
        path.closeSubpath()
        return path
    }
}

struct TerminalDisplayView: View {
    @ObservedObject var buffer: TerminalBuffer
    let theme: TerminalTheme
    let settings: CRTSettings
    var onText: (String) -> Void
    var onBreak: () -> Void
    var onEOF: () -> Void
    var onPaste: (String) -> Void
    var onCopy: () -> Void
    var onClear: () -> Void
    var focusToken: Int

    @State private var isScrolledUp = false
    @State private var scrollToBottomToken = 0

    var body: some View {
        ZStack(alignment: .bottomTrailing) {
            if theme.isPaperMode {
                teletypePaperViewport
            } else {
                crtMonitorViewport
            }

            if isScrolledUp {
                jumpToBottomButton
                    .padding(.trailing, theme.isPaperMode ? 40 : 24)
                    .padding(.bottom, theme.isPaperMode ? 18 : 20)
            }
        }
    }

    private var jumpToBottomButton: some View {
        Button {
            scrollToBottomToken += 1
        } label: {
            Label("Jump to Bottom", systemImage: "arrow.down.to.line")
                .font(.system(size: 11, weight: .semibold, design: .monospaced))
                .padding(.horizontal, 10)
                .padding(.vertical, 5)
                .background(.ultraThinMaterial, in: Capsule())
                .overlay(
                    Capsule()
                        .strokeBorder(theme.foregroundColor.opacity(0.45), lineWidth: 1)
                )
                .foregroundStyle(theme.isPaperMode ? Color.primary : theme.foregroundColor)
        }
        .buttonStyle(.plain)
        .shadow(color: .black.opacity(0.35), radius: 6, y: 2)
    }

    private var crtMonitorViewport: some View {
        let glassShape = CRTGlassShape(curvature: settings.curvature)

        return ZStack {
            Color(red: 0.01, green: 0.012, blue: 0.014)

            ZStack {
                theme.screenBackground

                TerminalScrollView(
                    buffer: buffer,
                    theme: theme,
                    settings: settings,
                    horizontalInset: 22,
                    verticalInset: 18,
                    onText: onText,
                    onBreak: onBreak,
                    onEOF: onEOF,
                    onPaste: onPaste,
                    onCopy: onCopy,
                    onClear: onClear,
                    onScrolledUpChanged: { scrolledUp in
                        isScrolledUp = scrolledUp
                    },
                    focusToken: focusToken,
                    scrollToBottomToken: scrollToBottomToken
                )

                if settings.scanlineIntensity > 0.01 {
                    Canvas { context, size in
                        let spacing: CGFloat = 3.0
                        let alpha = min(0.55, settings.scanlineIntensity * 0.42)
                        var y: CGFloat = 0
                        while y < size.height {
                            context.fill(
                                Path(CGRect(x: 0, y: y, width: size.width, height: 1.2)),
                                with: .color(Color.black.opacity(alpha))
                            )
                            y += spacing
                        }
                    }
                    .allowsHitTesting(false)
                }

                GeometryReader { geo in
                    ZStack {
                        RadialGradient(
                            stops: [
                                .init(color: .clear, location: 0.48),
                                .init(
                                    color: Color.black.opacity(min(0.88, 0.25 + settings.vignetteIntensity * 0.60)),
                                    location: 1.0
                                ),
                            ],
                            center: .center,
                            startRadius: min(geo.size.width, geo.size.height) * 0.25,
                            endRadius: max(geo.size.width, geo.size.height) * 0.72
                        )

                        RadialGradient(
                            colors: [Color.white.opacity(0.055), Color.clear],
                            center: UnitPoint(x: 0.20, y: 0.16),
                            startRadius: 10,
                            endRadius: max(geo.size.width, geo.size.height) * 0.45
                        )
                    }
                }
                .allowsHitTesting(false)
            }
            .clipShape(glassShape)
            .overlay(
                glassShape
                    .stroke(
                        LinearGradient(
                            colors: [Color.white.opacity(0.16), Color.black.opacity(0.82)],
                            startPoint: .topLeading,
                            endPoint: .bottomTrailing
                        ),
                        lineWidth: 2.5
                    )
                    .allowsHitTesting(false)
            )
        }
        .clipShape(RoundedRectangle(cornerRadius: 24, style: .continuous))
    }

    private var teletypePaperViewport: some View {
        ZStack(alignment: .top) {
            theme.screenBackground

            GeometryReader { _ in
                Canvas { context, size in
                    let marginWidth: CGFloat = 26
                    let leftSep = Path { p in
                        p.move(to: CGPoint(x: marginWidth, y: 0))
                        p.addLine(to: CGPoint(x: marginWidth, y: size.height))
                    }
                    let rightSep = Path { p in
                        p.move(to: CGPoint(x: size.width - marginWidth, y: 0))
                        p.addLine(to: CGPoint(x: size.width - marginWidth, y: size.height))
                    }
                    context.stroke(leftSep, with: .color(Color.brown.opacity(0.18)), style: StrokeStyle(lineWidth: 1, dash: [4, 4]))
                    context.stroke(rightSep, with: .color(Color.brown.opacity(0.18)), style: StrokeStyle(lineWidth: 1, dash: [4, 4]))

                    let holeSpacing: CGFloat = 24
                    var hy: CGFloat = 14
                    while hy < size.height {
                        let lh = CGRect(x: 7, y: hy - 5, width: 10, height: 10)
                        let rh = CGRect(x: size.width - 17, y: hy - 5, width: 10, height: 10)
                        context.fill(Path(ellipseIn: lh), with: .color(Color(red: 0.24, green: 0.22, blue: 0.20)))
                        context.fill(Path(ellipseIn: rh), with: .color(Color(red: 0.24, green: 0.22, blue: 0.20)))
                        hy += holeSpacing
                    }
                }
            }
            .allowsHitTesting(false)

            VStack(spacing: 0) {
                HStack {
                    Text("TELETYPE MODEL 33 ASR • 72-COL TRACTOR FEED")
                        .font(.system(size: 9.5, weight: .bold, design: .monospaced))
                        .foregroundStyle(Color(red: 0.25, green: 0.23, blue: 0.20))
                }
                .frame(maxWidth: .infinity)
                .frame(height: 22)
                .background(Color(red: 0.68, green: 0.67, blue: 0.64))

                TerminalScrollView(
                    buffer: buffer,
                    theme: theme,
                    settings: settings,
                    horizontalInset: 34,
                    verticalInset: 12,
                    onText: onText,
                    onBreak: onBreak,
                    onEOF: onEOF,
                    onPaste: onPaste,
                    onCopy: onCopy,
                    onClear: onClear,
                    onScrolledUpChanged: { scrolledUp in
                        isScrolledUp = scrolledUp
                    },
                    focusToken: focusToken,
                    scrollToBottomToken: scrollToBottomToken
                )
            }
        }
        .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(Color.black.opacity(0.55), lineWidth: 2)
        )
    }
}
