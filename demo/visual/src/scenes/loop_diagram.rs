//! Scene 3: the agent loop, the model, and the two tools it can call.

use fframes::{Duration, FFramesContext, Frame, Overlap, Scene, Svgr, Transform};

use crate::{
    ACCENT, CARD, GREEN, INK, LOOP_SECONDS, MONO, MUTED, SANS, SERIF, SOFT, TERM_MUTED, TERM_TEXT,
    W_MONO, W_SANS, W_SERIF,
    theme::{enter, point_on_path, rise, scene_in, scene_out, slide_x, travel, window},
};

const USER: (f32, f32, f32, f32) = (150.0, 300.0, 280.0, 170.0);
const LOOP: (f32, f32, f32, f32) = (530.0, 270.0, 400.0, 230.0);
const GROQ: (f32, f32, f32, f32) = (1030.0, 270.0, 390.0, 230.0);
const GET: (f32, f32, f32, f32) = (500.0, 620.0, 610.0, 250.0);
const SAVE: (f32, f32, f32, f32) = (1190.0, 620.0, 580.0, 250.0);

const PATH_GET: [(f32, f32); 4] = [(730.0, 500.0), (730.0, 570.0), (805.0, 570.0), (805.0, 612.0)];
const PATH_GET_BACK: [(f32, f32); 4] =
    [(805.0, 612.0), (805.0, 570.0), (730.0, 570.0), (730.0, 500.0)];
const PATH_SAVE: [(f32, f32); 4] =
    [(730.0, 500.0), (730.0, 570.0), (1480.0, 570.0), (1480.0, 612.0)];
const PATH_SAVE_BACK: [(f32, f32); 4] =
    [(1480.0, 612.0), (1480.0, 570.0), (730.0, 570.0), (730.0, 500.0)];

#[derive(Debug)]
pub struct LoopScene;

impl Scene for LoopScene {
    fn duration(&self) -> Duration<'_> {
        Duration::Seconds(LOOP_SECONDS)
    }

    fn overlap(&self) -> Overlap {
        Overlap::Previous(crate::OVERLAP)
    }


    fn render_frame<'a>(&'a self, frame: Frame, _ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
        let get_active = window(&frame, 1.85, 4.35);
        let save_active = window(&frame, 5.55, 8.05);

        let get_rows = [
            "arXiv search",
            "drop seen IDs",
            "summarize each paper",
        ];
        let save_rows = [
            "merge by arXiv ID",
            "atomic write",
            "commit seen state",
        ];

        let get_rows_svg: Vec<Svgr> = get_rows
            .iter()
            .enumerate()
            .map(|(i, row)| {
                let start = 2.30 + i as f32 * 0.13;
                fframes::svgr!(<g
                    opacity={enter(&frame, start)}
                    transform={Transform::translate(8.0 * (1.0 - enter(&frame, start)), 0)}>
                    <rect x={GET.0 + 32.0} y={748.0 + i as f32 * 38.0 - 11.0} width="10" height="10" fill={ACCENT} />
                    <text x={GET.0 + 56.0} y={748.0 + i as f32 * 38.0} font-family={SANS} font-weight={W_SANS} font-size="27" fill={INK}>{*row}</text>
                </g>)
            })
            .collect();

        let save_rows_svg: Vec<Svgr> = save_rows
            .iter()
            .enumerate()
            .map(|(i, row)| {
                let start = 5.95 + i as f32 * 0.13;
                fframes::svgr!(<g
                    opacity={enter(&frame, start)}
                    transform={Transform::translate(8.0 * (1.0 - enter(&frame, start)), 0)}>
                    <rect x={SAVE.0 + 32.0} y={748.0 + i as f32 * 38.0 - 11.0} width="10" height="10" fill={GREEN} />
                    <text x={SAVE.0 + 56.0} y={748.0 + i as f32 * 38.0} font-family={SANS} font-weight={W_SANS} font-size="27" fill={INK}>{*row}</text>
                </g>)
            })
            .collect();

        let p1 = travel(&frame, 2.10);
        let pos1 = point_on_path(&PATH_GET, p1);
        let p1b = travel(&frame, 4.35);
        let pos1b = point_on_path(&PATH_GET_BACK, p1b);
        let p2 = travel(&frame, 5.65);
        let pos2 = point_on_path(&PATH_SAVE, p2);
        let p2b = travel(&frame, 8.05);
        let pos2b = point_on_path(&PATH_SAVE_BACK, p2b);

        let pulse = 0.55 + 0.45 * ((frame.seconds() * 3.2).sin() * 0.5 + 0.5);
        let loop_angle = frame.seconds() * 1.6;
        let loop_dot = (
            850.0 + 38.0 * loop_angle.cos(),
            365.0 + 38.0 * loop_angle.sin(),
        );

        let arrow_draw = enter(&frame, 0.20);
        let groq_draw = enter(&frame, 0.45);
        let return_draw = enter(&frame, 0.70);
        let bus_draw = enter(&frame, 0.95);

        fframes::svgr!(<g opacity={scene_in(&frame) * scene_out(&frame, LOOP_SECONDS)}>
            <text x="150" y="192" font-family={SERIF} font-weight={W_SERIF} font-size="52" fill={INK}>"The model decides. The loop executes."</text>

            // user message
            <g
                opacity={enter(&frame, 0.0)}
                transform={Transform::translate(slide_x(&frame, 0.0, -90.0), rise(&frame, 0.0, 24.0))}>
                <rect x={USER.0} y={USER.1} width={USER.2} height={USER.3} rx="10" fill={CARD} stroke={INK} stroke-width="1.6" />
                <text x={USER.0 + 26.0} y={USER.1 + 38.0} font-family={MONO} font-weight={W_MONO} font-size="22" letter-spacing="2" fill={MUTED}>"YOU"</text>
                <text x={USER.0 + 26.0} y={USER.1 + 88.0} font-family={SANS} font-weight={W_SANS} font-size="30" fill={INK}>"Find new papers"</text>
                <text x={USER.0 + 26.0} y={USER.1 + 126.0} font-family={SANS} font-weight={W_SANS} font-size="30" fill={INK}>"on agents."</text>
            </g>

            // user -> loop
            <path d={format!("M430 385 H{}", 430.0 + 88.0 * arrow_draw)} stroke={INK} stroke-width="2.5" fill="none" />
            <polygon
                points={format!("530,385 {},376 {},394", 530.0 - 14.0, 530.0 - 14.0)}
                fill={INK}
                opacity={enter(&frame, 0.45)}
            />

            // agent loop block
            <g opacity={enter(&frame, 0.15)} transform={Transform::translate(0, rise(&frame, 0.15, 40.0))}>
                <rect x={LOOP.0} y={LOOP.1} width={LOOP.2} height={LOOP.3} rx="16" fill={INK} />
                <text x={LOOP.0 + 32.0} y={LOOP.1 + 48.0} font-family={MONO} font-weight={W_MONO} font-size="30" fill={TERM_TEXT}>"agent/loop.py"</text>
                <text x={LOOP.0 + 32.0} y={LOOP.1 + 94.0} font-family={MONO} font-weight={W_MONO} font-size="25" fill={TERM_MUTED}>"MAX_TURNS = 10"</text>
                <text x={LOOP.0 + 32.0} y={LOOP.1 + 136.0} font-family={MONO} font-weight={W_MONO} font-size="25" fill={TERM_MUTED}>"messages"</text>
                <circle cx="850" cy="365" r="38" fill="none" stroke={TERM_MUTED} stroke-width="2" opacity="0.4" />
                <circle cx={loop_dot.0} cy={loop_dot.1} r="7" fill={ACCENT} />
            </g>

            // loop -> groq
            <path d={format!("M930 385 H{}", 930.0 + 76.0 * groq_draw)} stroke={INK} stroke-width="2.5" fill="none" />
            <polygon
                points={format!("1030,385 {},376 {},394", 1030.0 - 14.0, 1030.0 - 14.0)}
                fill={INK}
                opacity={enter(&frame, 0.65)}
            />
            <text x="978" y="356" text-anchor="middle" font-family={MONO} font-weight={W_MONO} font-size="17" fill={MUTED} opacity={enter(&frame, 0.55)}>"messages"</text>

            // groq card
            <g opacity={enter(&frame, 0.40)} transform={Transform::translate(0, rise(&frame, 0.40, 40.0))}>
                <rect x={GROQ.0} y={GROQ.1} width={GROQ.2} height={GROQ.3} rx="16" fill={CARD} stroke={SOFT} stroke-width="1.6" />
                <text x={GROQ.0 + 32.0} y={GROQ.1 + 42.0} font-family={MONO} font-weight={W_MONO} font-size="22" letter-spacing="2.4" fill={MUTED}>"GROQ"</text>
                <text x={GROQ.0 + 32.0} y={GROQ.1 + 92.0} font-family={MONO} font-weight={W_MONO} font-size="28" fill={INK}>"qwen/qwen3.8-27b"</text>
                <text x={GROQ.0 + 32.0} y={GROQ.1 + 136.0} font-family={MONO} font-weight={W_MONO} font-size="24" fill={MUTED}>"tool_choice: auto"</text>
                <circle cx={GROQ.0 + GROQ.2 - 34.0} cy={GROQ.1 + 34.0} r="8" fill={GREEN} opacity={pulse} />
            </g>

            // groq -> loop, the tool calls come back
            <path d={format!("M1030 455 H{}", 1030.0 - 76.0 * return_draw)} stroke={INK} stroke-width="2.5" fill="none" />
            <polygon
                points={format!("940,455 {},446 {},464", 940.0 + 14.0, 940.0 + 14.0)}
                fill={INK}
                opacity={enter(&frame, 0.90)}
            />
            <text x="978" y="492" text-anchor="middle" font-family={MONO} font-weight={W_MONO} font-size="17" fill={MUTED} opacity={enter(&frame, 0.80)}>"tool calls"</text>

            // loop -> tool bus
            <path d={format!("M730 500 V{}", 500.0 + 62.0 * bus_draw)} stroke={INK} stroke-width="2.5" fill="none" />
            <path d={format!("M730 570 H{}", 730.0 + (1480.0 - 730.0) * bus_draw)} stroke={INK} stroke-width="2.5" fill="none" />
            <path d={format!("M805 570 V{}", 570.0 + 42.0 * bus_draw)} stroke={INK} stroke-width="2.5" fill="none" />
            <path d={format!("M1480 570 V{}", 570.0 + 42.0 * bus_draw)} stroke={INK} stroke-width="2.5" fill="none" />
            <polygon points="797,612 813,612 805,624" fill={INK} opacity={enter(&frame, 1.85)} />
            <polygon points="1472,612 1488,612 1480,624" fill={INK} opacity={enter(&frame, 1.85)} />

            // tool cards
            <g opacity={enter(&frame, 0.85)} transform={Transform::translate(slide_x(&frame, 0.85, -60.0), 0)}>
                <rect x={GET.0} y={GET.1} width={GET.2} height={GET.3} rx="14" fill={CARD} stroke={SOFT} stroke-width="1.5" />
                <rect x={GET.0} y={GET.1} width={GET.2} height={GET.3} rx="14" fill="none" stroke={ACCENT} stroke-width="4" opacity={get_active} />
                <text x={GET.0 + 32.0} y={GET.1 + 42.0} font-family={MONO} font-weight={W_MONO} font-size="30" fill={INK}>"get_new_papers"</text>
                <text x={GET.0 + 32.0} y={GET.1 + 74.0} font-family={MONO} font-weight={W_MONO} font-size="22" fill={MUTED}>"topic, max_results"</text>
                <rect x={GET.0 + GET.2 - 110.0} y={GET.1 + 18.0} width="78" height="36" rx="18" fill={INK} opacity={get_active} />
                <text x={GET.0 + GET.2 - 71.0} y={GET.1 + 43.0} text-anchor="middle" font-family={MONO} font-weight={W_MONO} font-size="22" fill={TERM_TEXT} opacity={get_active}>"+10"</text>
                {get_rows_svg}
            </g>

            <g opacity={enter(&frame, 0.90)} transform={Transform::translate(slide_x(&frame, 0.90, 60.0), 0)}>
                <rect x={SAVE.0} y={SAVE.1} width={SAVE.2} height={SAVE.3} rx="14" fill={CARD} stroke={SOFT} stroke-width="1.5" />
                <rect x={SAVE.0} y={SAVE.1} width={SAVE.2} height={SAVE.3} rx="14" fill="none" stroke={GREEN} stroke-width="4" opacity={save_active} />
                <text x={SAVE.0 + 32.0} y={SAVE.1 + 42.0} font-family={MONO} font-weight={W_MONO} font-size="30" fill={INK}>"save_digest"</text>
                <text x={SAVE.0 + 32.0} y={SAVE.1 + 74.0} font-family={MONO} font-weight={W_MONO} font-size="22" fill={MUTED}>"no arguments"</text>
                <rect x={SAVE.0 + SAVE.2 - 118.0} y={SAVE.1 + 18.0} width="86" height="36" rx="18" fill={GREEN} opacity={save_active} />
                <text x={SAVE.0 + SAVE.2 - 75.0} y={SAVE.1 + 43.0} text-anchor="middle" font-family={MONO} font-weight={W_MONO} font-size="22" fill={TERM_TEXT} opacity={save_active}>"1 file"</text>
                {save_rows_svg}
            </g>

            // tool call labels
            <text x={GET.0 + GET.2 / 2.0 + 30.0} y="602" font-family={MONO} font-weight={W_MONO} font-size="19" letter-spacing="2" fill={ACCENT} opacity={get_active}>"TOOL CALL"</text>
            <text x={SAVE.0 + SAVE.2 / 2.0 + 30.0} y="602" font-family={MONO} font-weight={W_MONO} font-size="19" letter-spacing="2" fill={GREEN} opacity={save_active}>"TOOL CALL"</text>

            // travelling results
            <circle cx={pos1.0} cy={pos1.1} r="9" fill={ACCENT} opacity={window(&frame, 2.10, 2.95)} />
            <circle cx={pos1.0} cy={pos1.1} r="20" fill={ACCENT} opacity={0.18 * window(&frame, 2.10, 2.95)} />
            <circle cx={pos1b.0} cy={pos1b.1} r="9" fill={ACCENT} opacity={window(&frame, 4.35, 5.15)} />
            <circle cx={pos2.0} cy={pos2.1} r="9" fill={GREEN} opacity={window(&frame, 5.65, 6.55)} />
            <circle cx={pos2b.0} cy={pos2b.1} r="9" fill={GREEN} opacity={window(&frame, 8.05, 8.85)} />

            // the result of the whole run
            <g
                opacity={enter(&frame, 8.95)}
                transform={Transform::translate(0, rise(&frame, 8.95, 24.0))}>
                <rect x="610" y="872" width="700" height="56" rx="28" fill={INK} />
                <text x="960" y="909" text-anchor="middle" font-family={SANS} font-weight={W_SANS} font-size="28" fill={TERM_TEXT}>"10 papers saved to digest/2026-10-06.md"</text>
            </g>

            <text x="150" y="970" font-family={SANS} font-weight={W_SANS} font-size="28" fill={MUTED} opacity={enter(&frame, 11.0)}>"Every tool result goes back into messages."</text>
        </g>)
    }
}
