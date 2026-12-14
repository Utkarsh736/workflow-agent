//! Scene 2: one command in, one digest out.

use fframes::{Duration, FFramesContext, Frame, Overlap, Scene, Svgr, Transform, animation::Easing};

use crate::{
    ACCENT, ACCENT_SOFT, CARD, DIGEST_SECONDS, DARK, DARK_EDGE, GREEN_SOFT, INK, MARGIN, MONO,
    MUTED, SANS, SERIF, SOFT, TERM_MUTED, TERM_TEXT, W_MONO, W_SANS, W_SERIF,
    theme::{
        cursor_on, enter, hard_shadow, mono_advance, rise, scene_in, scene_out, slide_x, typed,
    },
};

const TX: f32 = MARGIN;
const TY: f32 = 220.0;
const TW: f32 = 900.0;
const TH: f32 = 560.0;

const DX: f32 = 1110.0;
const DY: f32 = 165.0;
const DW: f32 = 660.0;
const DH: f32 = 770.0;

const COMMAND: [&str; 3] = [
    "$ uv run run_agent.py \\",
    "    \"Find new papers on 'agents'.\" \\",
    "    \"Save a digest.\"",
];

/// (start seconds, text)
const OUTPUT: [(f32, &str); 3] = [
    (2.65, "[tool] get_new_papers(topic=\"agents\")"),
    (3.15, "[tool] save_digest()"),
    (3.70, "[agent] saved → digest/2026-10-06.md"),
];

#[derive(Debug)]
pub struct DigestScene;

impl Scene for DigestScene {
    fn duration(&self) -> Duration<'_> {
        Duration::Seconds(DIGEST_SECONDS)
    }

    fn overlap(&self) -> Overlap {
        Overlap::Previous(crate::OVERLAP)
    }


    fn render_frame<'a>(&'a self, mut frame: Frame, ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
        // Typing is monospaced, so one measured advance positions the cursor.
        let advance = mono_advance(&mut frame, ctx, 28, W_MONO);
        let typed_lines = [
            typed(COMMAND[0], &frame, 0.30, 46.0),
            typed(COMMAND[1], &frame, 0.92, 46.0),
            typed(COMMAND[2], &frame, 1.52, 46.0),
        ];
        let cursor_line = if frame.seconds() < 0.92 {
            0
        } else if frame.seconds() < 1.52 {
            1
        } else {
            2
        };
        let cursor_x = TX + 44.0 + advance * typed_lines[cursor_line].chars().count() as f32 + 3.0;
        let cursor_y = 300.0 + cursor_line as f32 * 52.0;
        let show_cursor = frame.seconds() < 2.55 && cursor_on(&frame);

        let output: Vec<Svgr> = OUTPUT
            .iter()
            .enumerate()
            .map(|(i, (start, line))| {
                let prefix_end = line.find(' ').map(|n| n + 1).unwrap_or(0);
                let (prefix, rest) = line.split_at(prefix_end);
                let color = if prefix.starts_with("[agent]") {
                    GREEN_SOFT
                } else {
                    TERM_TEXT
                };
                fframes::svgr!(<g
                    opacity={enter(&frame, *start)}
                    transform={Transform::translate(0, rise(&frame, *start, 20.0))}>
                    <text x={TX + 44.0} y={520.0 + i as f32 * 48.0} font-family={MONO} font-weight={W_MONO} font-size="28" fill={color}>
                        <tspan fill={if prefix.starts_with("[agent]") { GREEN_SOFT } else { ACCENT_SOFT }}>{prefix}</tspan>
                        {rest}
                    </text>
                </g>)
            })
            .collect();

        let sheet_tilt = 2.4;
        let sheet_shift = slide_x(&frame, 0.12, 180.0);
        let entries: Vec<(&str, &str, [&str; 2])> = vec![
            (
                "Memory Canonicalization: A Framework…",
                "arxiv.org/abs/2610.05124",
                ["", ""],
            ),
            (
                "SparseCraft: Agentic Hardware-Software…",
                "arxiv.org/abs/2610.05037",
                ["", ""],
            ),
            (
                "COPEX: Benchmarking LLM Robustness…",
                "arxiv.org/abs/2610.04378",
                ["", ""],
            ),
        ];

        let more_entries: Vec<Svgr> = entries
            .iter()
            .enumerate()
            .map(|(i, (title, url, _))| {
                let start = 1.55 + i as f32 * 0.16;
                let y = 500.0 + i as f32 * 92.0;
                fframes::svgr!(<g
                    opacity={enter(&frame, start)}
                    transform={Transform::translate(0, rise(&frame, start, 18.0))}>
                    <text x="42" y={y} font-family={SERIF} font-weight={W_SERIF} font-size="28" fill={INK}>{*title}</text>
                    <text x="42" y={y + 30.0} font-family={MONO} font-weight={W_MONO} font-size="21" fill={MUTED}>{*url}</text>
                </g>)
            })
            .collect();

        fframes::svgr!(<g opacity={scene_in(&frame) * scene_out(&frame, DIGEST_SECONDS)}>
            <g
                opacity={enter(&frame, 0.0)}
                transform={Transform::translate(slide_x(&frame, 0.0, -150.0), 0)}>
                {hard_shadow(TX, TY, TW, TH, 18.0)}
                <rect x={TX} y={TY} width={TW} height={TH} rx="18" fill={DARK} />
                <rect x={TX} y={TY + 54.0} width={TW} height="1" fill={DARK_EDGE} />
                <text x={TX + 32.0} y={TY + 36.0} font-family={MONO} font-weight={W_MONO} font-size="24" fill={TERM_MUTED}>"sh — workflow-agent"</text>
                <circle cx={TX + TW - 34.0} cy={TY + 27.0} r="5" fill={ACCENT} />

                <text x={TX + 44.0} y="308" font-family={MONO} font-weight={W_MONO} font-size="28" fill={TERM_TEXT}>
                    <tspan fill={ACCENT_SOFT}>"$ "</tspan>{typed_lines[0].chars().skip(2).collect::<String>()}
                </text>
                <text x={TX + 44.0} y="360" font-family={MONO} font-weight={W_MONO} font-size="28" fill={TERM_TEXT}>{typed_lines[1].clone()}</text>
                <text x={TX + 44.0} y="412" font-family={MONO} font-weight={W_MONO} font-size="28" fill={TERM_TEXT}>{typed_lines[2].clone()}</text>
                {if show_cursor {
                    fframes::svgr!(<rect x={cursor_x} y={cursor_y} width="15" height="30" fill={ACCENT_SOFT} />)
                } else {
                    Svgr::empty()
                }}
                {output}
            </g>

            <g
                opacity={enter(&frame, 0.12)}
                transform={format!("translate({} {}) rotate({})", DX + sheet_shift, DY, sheet_tilt)}>
                {hard_shadow(0.0, 0.0, DW, DH, 6.0)}
                <rect width={DW} height={DH} rx="6" fill={CARD} stroke="#d2c5b0" stroke-width="1.5" />
                <rect width={DW} height="9" rx="4" fill={ACCENT} />
                <text x="42" y="102" font-family={SERIF} font-weight={W_SERIF} font-size="38" fill={INK}>"arXiv Digest — 2026-10-06"</text>
                <text x="42" y="144" font-family={MONO} font-weight={W_MONO} font-size="25" fill={MUTED}>"10 new papers."</text>
                <path d="M42 174 H618" stroke={SOFT} stroke-width="1.5" />

                <g opacity={enter(&frame, 0.85)} transform={Transform::translate(0, rise(&frame, 0.85, 24.0))}>
                    <text x="42" y="238" font-family={SERIF} font-weight={W_SERIF} font-size="31" fill={INK}>"AgentPrivArena: Evaluating and"</text>
                    <text x="42" y="274" font-family={SERIF} font-weight={W_SERIF} font-size="31" fill={INK}>"Auditing Real-world AI Agent Privacy"</text>
                    <text x="42" y="310" font-family={MONO} font-weight={W_MONO} font-size="21" fill={MUTED}>"arxiv.org/abs/2610.06454"</text>
                    <text x="42" y="360" font-family={SANS} font-weight={W_SANS} font-size="26" fill={INK}>"A framework for evaluating LLM agent"</text>
                    <text x="42" y="392" font-family={SANS} font-weight={W_SANS} font-size="26" fill={INK}>"privacy with authentic MCP tools."</text>
                </g>
                <path d="M42 434 H618" stroke={SOFT} stroke-width="1.2" />
                {more_entries}

                <g
                    opacity={enter(&frame, 4.75)}
                    transform="translate(532 714) rotate(-9)">
                    <g transform={frame.animate(fframes::timeline!(
                        at 4.75, animate Transform::scale(1.6) => Transform::scale(1.0),
                            Easing::Spring { mass: 1.0, stiffness: 300.0, damping: 20.0 },
                    ))}>
                        <rect x="-72" y="-26" width="144" height="52" rx="26" fill="none" stroke={ACCENT} stroke-width="4" />
                        <text y="10" text-anchor="middle" font-family={MONO} font-weight={W_MONO} font-size="30" letter-spacing="3" fill={ACCENT}>"SAVED"</text>
                    </g>
                </g>
            </g>

            <g
                opacity={enter(&frame, 5.05)}
                transform={Transform::translate(0, rise(&frame, 5.05, 34.0))}
                font-family={SERIF}
                font-weight={W_SERIF}
                font-size="43"
                fill={INK}>
                <text x={MARGIN} y="878">"You describe the run."</text>
                <text x={MARGIN} y="930">"The model picks the tools."</text>
            </g>
        </g>)
    }
}
