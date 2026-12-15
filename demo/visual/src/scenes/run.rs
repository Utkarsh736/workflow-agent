//! Scene 5: run it, then sign off.

use fframes::{Duration, FFramesContext, Frame, Overlap, Scene, Svgr, Transform};

use crate::{
    ACCENT, ACCENT_SOFT, DARK, DARK_EDGE, GREEN_SOFT, INK, MARGIN, MONO, MUTED, RUN_SECONDS, SANS,
    SERIF, TERM_MUTED, TERM_TEXT, W_MONO, W_SANS, W_SERIF,
    theme::{
        cursor_on, enter, hard_shadow, leave, measure, mono_advance, rise, scene_in, typed,
    },
};

const TX: f32 = 250.0;
const TY: f32 = 230.0;
const TW: f32 = 1420.0;
const TH: f32 = 430.0;

const COMMAND: [&str; 3] = [
    "$ uv sync",
    "$ uv run run_agent.py \\",
    "    \"Find new papers on 'agents'. Save a digest.\"",
];

#[derive(Debug)]
pub struct RunScene;

impl Scene for RunScene {
    fn duration(&self) -> Duration<'_> {
        Duration::Seconds(RUN_SECONDS)
    }

    fn overlap(&self) -> Overlap {
        Overlap::Previous(crate::OVERLAP)
    }


    fn render_frame<'a>(&'a self, mut frame: Frame, ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
        let advance = mono_advance(&mut frame, ctx, 30, W_MONO);
        let typed_lines = [
            typed(COMMAND[0], &frame, 0.30, 42.0),
            typed(COMMAND[1], &frame, 0.72, 42.0),
            typed(COMMAND[2], &frame, 1.22, 42.0),
        ];
        let cursor_line = if frame.seconds() < 0.72 {
            0
        } else if frame.seconds() < 1.22 {
            1
        } else {
            2
        };
        let prefix_chars = if cursor_line < 2 { 2 } else { 0 };
        let cursor_x =
            TX + 48.0 + advance * (typed_lines[cursor_line].chars().count() + prefix_chars) as f32 + 3.0;
        let cursor_y = 308.0 + cursor_line as f32 * 54.0;
        let show_cursor = frame.seconds() < 2.9 && cursor_on(&frame);

        let word = "workflow-agent";
        let word_width = measure(&mut frame, ctx, word, SERIF, 170, W_SERIF);
        let dot_x = MARGIN + word_width + 20.0;
        let dot_pulse = 0.75 + 0.25 * ((frame.seconds() * 2.4).sin() * 0.5 + 0.5);
        let end_x = MARGIN
            + 4.0
            + mono_advance(&mut frame, ctx, 28, W_MONO) * COMMAND[2].chars().count() as f32
            + 4.0;

        fframes::svgr!(<g opacity={scene_in(&frame)}>
            // terminal
            <g
                opacity={enter(&frame, 0.0) * leave(&frame, 4.30)}
                transform={Transform::translate(0, -46.0 * (1.0 - leave(&frame, 4.30)))}>
                {hard_shadow(TX, TY, TW, TH, 18.0)}
                <rect x={TX} y={TY} width={TW} height={TH} rx="18" fill={DARK} />
                <rect x={TX} y={TY + 56.0} width={TW} height="1" fill={DARK_EDGE} />
                <text x={TX + 32.0} y={TY + 37.0} font-family={MONO} font-weight={W_MONO} font-size="24" fill={TERM_MUTED}>"sh — workflow-agent"</text>
                <circle cx={TX + TW - 34.0} cy={TY + 28.0} r="5" fill={ACCENT} />

                <text x={TX + 48.0} y="338" font-family={MONO} font-weight={W_MONO} font-size="30" fill={TERM_TEXT}>
                    <tspan fill={ACCENT_SOFT}>"$ "</tspan>{typed_lines[0].chars().skip(2).collect::<String>()}
                </text>
                <text x={TX + 48.0} y="392" font-family={MONO} font-weight={W_MONO} font-size="30" fill={TERM_TEXT}>
                    <tspan fill={ACCENT_SOFT}>"$ "</tspan>{typed_lines[1].chars().skip(2).collect::<String>()}
                </text>
                <text x={TX + 48.0} y="446" font-family={MONO} font-weight={W_MONO} font-size="30" fill={TERM_TEXT}>{typed_lines[2].clone()}</text>
                {if show_cursor {
                    fframes::svgr!(<rect x={cursor_x} y={cursor_y} width="16" height="32" fill={ACCENT_SOFT} />)
                } else {
                    Svgr::empty()
                }}

                <g opacity={enter(&frame, 2.55)} transform={Transform::translate(0, rise(&frame, 2.55, 18.0))}>
                    <text x={TX + 48.0} y="560" font-family={MONO} font-weight={W_MONO} font-size="28" fill={GREEN_SOFT}>"10 new papers → digest/2026-10-06.md"</text>
                </g>

                <text x={TX + 48.0} y={TY + TH - 36.0} font-family={MONO} font-weight={W_MONO} font-size="22" fill={TERM_MUTED} opacity={enter(&frame, 0.9)}>"Python 3.12+ · uv · GROQ_API_KEY"</text>
            </g>

            // sign-off
            <g
                opacity={enter(&frame, 4.62)}
                transform={Transform::translate(0, rise(&frame, 4.62, 54.0))}>
                <text x={MARGIN} y="474" font-family={SERIF} font-weight={W_SERIF} font-size="170" fill={INK}>{word}</text>
                <rect x={dot_x} y="424" width="22" height="22" fill={ACCENT} opacity={dot_pulse} />

                <text x={MARGIN + 4.0} y="566" font-family={SANS} font-weight={W_SANS} font-size="40" fill={INK}>"A daily arXiv digest that remembers what it showed you."</text>

                <path
                    d="M150 620 H1770"
                    stroke={INK}
                    stroke-width="2"
                    stroke-dasharray="1620"
                    stroke-dashoffset={1620.0 * (1.0 - enter(&frame, 5.1))}
                />

                <g
                    opacity={enter(&frame, 5.25)}
                    transform={Transform::translate(0, rise(&frame, 5.25, 24.0))}>
                    <text x={MARGIN + 4.0} y="696" font-family={MONO} font-weight={W_MONO} font-size="30" fill={INK}>
                        <tspan fill={ACCENT}>"$ "</tspan>"uv run run_agent.py \\"
                    </text>
                    <text x={MARGIN + 4.0} y="744" font-family={MONO} font-weight={W_MONO} font-size="28" fill={INK}>"    \"Find new papers on 'agents'. Save a digest.\""</text>
                    {if cursor_on(&frame) {
                        fframes::svgr!(<rect x={end_x} y="720" width="15" height="30" fill={ACCENT} />)
                    } else {
                        Svgr::empty()
                    }}
                </g>

                <g font-family={MONO} font-weight={W_MONO} font-size="27" fill={MUTED} opacity={enter(&frame, 5.8)}>
                    <text x={MARGIN + 4.0} y="866">"github.com/Utkarsh736/workflow-agent"</text>
                    <text x="1770" y="866" text-anchor="end">"MIT"</text>
                </g>
            </g>
        </g>)
    }
}
