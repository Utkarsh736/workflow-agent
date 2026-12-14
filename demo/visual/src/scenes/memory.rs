//! Scene 4: two kinds of memory. A scratchpad for one run, and a persistent seen list.

use fframes::{Duration, FFramesContext, Frame, Overlap, Scene, Svgr, Transform};

use crate::{
    ACCENT, CARD, GREEN, INK, MEMORY_SECONDS, MONO, MUTED, SANS, SERIF, SOFT, W_MONO, W_SANS,
    W_SERIF,
    theme::{enter, hard_shadow, leave, rise, scene_in, scene_out, slide_x, travel, window},
};

const LEFT: (f32, f32, f32, f32) = (150.0, 265.0, 790.0, 620.0);
const RIGHT: (f32, f32, f32, f32) = (980.0, 265.0, 790.0, 620.0);

/// (x, y, rotation, start, id)
const SLIPS: [(f32, f32, f32, f32, &str); 4] = [
    (220.0, 530.0, -7.0, 0.85, "2610.06454"),
    (345.0, 516.0, -2.0, 1.00, "2610.05124"),
    (470.0, 508.0, 3.0, 1.15, "2610.05037"),
    (595.0, 520.0, 8.0, 1.30, "2610.04378"),
];

const DB_ROWS: [(f32, &str); 4] = [
    (1.55, "2610.06454"),
    (1.72, "2610.05124"),
    (1.89, "2610.05037"),
    (2.06, "2610.04378"),
];

#[derive(Debug)]
pub struct MemoryScene;

impl Scene for MemoryScene {
    fn duration(&self) -> Duration<'_> {
        Duration::Seconds(MEMORY_SECONDS)
    }

    fn overlap(&self) -> Overlap {
        Overlap::Previous(crate::OVERLAP)
    }


    fn render_frame<'a>(&'a self, frame: Frame, _ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
        let clear = enter(&frame, 5.15);
        let slips: Vec<Svgr> = SLIPS
            .iter()
            .map(|(x, y, rot, start, id)| {
                let drop = rise(&frame, *start, -520.0);
                let gone = leave(&frame, 5.5);
                fframes::svgr!(<g
                    opacity={enter(&frame, *start) * gone}
                    transform={format!("translate({} {}) rotate({})", x, y + drop, rot)}>
                    <rect width="210" height="236" rx="6" fill={CARD} stroke="#d2c5b0" stroke-width="1.4" />
                    <rect width="7" height="236" fill={ACCENT} />
                    <rect x="26" y="36" width="150" height="10" rx="2" fill={INK} opacity="0.85" />
                    <rect x="26" y="56" width="120" height="10" rx="2" fill={INK} opacity="0.85" />
                    <rect x="26" y="76" width="140" height="10" rx="2" fill={INK} opacity="0.7" />
                    <rect x="26" y="126" width="158" height="6" rx="2" fill={MUTED} opacity="0.35" />
                    <rect x="26" y="144" width="132" height="6" rx="2" fill={MUTED} opacity="0.35" />
                    <text x="26" y="208" font-family={MONO} font-weight={W_MONO} font-size="22" fill={MUTED}>{*id}</text>
                </g>)
            })
            .collect();

        let db_rows: Vec<Svgr> = DB_ROWS
            .iter()
            .map(|(start, id)| {
                fframes::svgr!(<g
                    opacity={enter(&frame, *start)}
                    transform={Transform::translate(0, rise(&frame, *start, 16.0))}>
                    <circle cx="26" cy="540" r="6" fill={GREEN} />
                    <text x="48" y="549" font-family={MONO} font-weight={W_MONO} font-size="24" fill={INK}>{*id}</text>
                </g>)
            })
            .collect();

        // The row list starts at 1.55 s; shift each row down by index.
        let db_rows: Vec<Svgr> = db_rows
            .into_iter()
            .enumerate()
            .map(|(i, row)| {
                fframes::svgr!(<g transform={Transform::translate(0, i as f32 * 36.0)}>{row}</g>)
            })
            .collect();

        let count = (10.0 * enter(&frame, 1.35)).round() as i32;
        let scan_y = 480.0 + 330.0 * travel(&frame, 5.15);

        fframes::svgr!(<g opacity={scene_in(&frame) * scene_out(&frame, MEMORY_SECONDS)}>
            <text x="150" y="192" font-family={SERIF} font-weight={W_SERIF} font-size="52" fill={INK}>"The run is temporary. The memory is not."</text>

            // left: process-local run store
            <g
                opacity={enter(&frame, 0.05)}
                transform={Transform::translate(slide_x(&frame, 0.05, -90.0), 0)}>
                {hard_shadow(LEFT.0, LEFT.1, LEFT.2, LEFT.3, 16.0)}
                <rect x={LEFT.0} y={LEFT.1} width={LEFT.2} height={LEFT.3} rx="16" fill={CARD} stroke={SOFT} stroke-width="1.5" />
                <text x={LEFT.0 + 50.0} y={LEFT.1 + 78.0} font-family={SERIF} font-weight={W_SERIF} font-size="54" fill={INK}>"Run store"</text>
                <text x={LEFT.0 + 52.0} y={LEFT.1 + 120.0} font-family={MONO} font-weight={W_MONO} font-size="23" fill={MUTED}>"agent/sessions.py"</text>
                <text x={LEFT.0 + 52.0} y={LEFT.1 + 158.0} font-family={SANS} font-weight={W_SANS} font-size="27" fill={MUTED}>"process-local / lost on restart"</text>

                <rect x={LEFT.0 + 50.0} y={LEFT.1 + 205.0} width="690" height="330" rx="12" fill="#eee5d5" stroke="#cdbfa8" stroke-width="1.5" stroke-dasharray="8 7" />
                {slips}

                // the process exits, the tray empties
                <rect x={LEFT.0 + 50.0} y={scan_y} width="690" height="3" fill={ACCENT} opacity={window(&frame, 5.15, 5.85)} />
                <text x={LEFT.0 + 50.0} y={LEFT.1 + 578.0} font-family={MONO} font-weight={W_MONO} font-size="26" fill={ACCENT} opacity={clear}>"process exits → run cleared"</text>
            </g>

            // divider
            <path d="M960 300 V850" stroke="#c9bda8" stroke-width="1.5" stroke-dasharray="7 8" opacity={enter(&frame, 0.45)} />
            <g opacity={enter(&frame, 0.50)}>
                <circle cx="960" cy="575" r="34" fill={CARD} stroke={SOFT} stroke-width="1.5" />
                <text x="960" y="588" text-anchor="middle" font-family={SERIF} font-weight={W_SERIF} font-size="32" font-style="italic" fill={ACCENT}>"vs"</text>
            </g>

            // right: persistent seen memory
            <g
                opacity={enter(&frame, 0.12)}
                transform={Transform::translate(slide_x(&frame, 0.12, 90.0), 0)}>
                {hard_shadow(RIGHT.0, RIGHT.1, RIGHT.2, RIGHT.3, 16.0)}
                <rect x={RIGHT.0} y={RIGHT.1} width={RIGHT.2} height={RIGHT.3} rx="16" fill={CARD} stroke={SOFT} stroke-width="1.5" />
                <text x={RIGHT.0 + 50.0} y={RIGHT.1 + 78.0} font-family={SERIF} font-weight={W_SERIF} font-size="54" fill={INK}>"Seen memory"</text>
                <text x={RIGHT.0 + 52.0} y={RIGHT.1 + 120.0} font-family={MONO} font-weight={W_MONO} font-size="23" fill={MUTED}>"data/memory.db"</text>
                <text x={RIGHT.0 + 52.0} y={RIGHT.1 + 158.0} font-family={SANS} font-weight={W_SANS} font-size="27" fill={GREEN}>"SQLite / survives restarts"</text>

                <text x={RIGHT.0 + RIGHT.2 - 50.0} y={RIGHT.1 + 92.0} text-anchor="end" font-family={SERIF} font-weight={W_SERIF} font-size="96" fill={ACCENT}>{format!("{count}")}</text>
                <text x={RIGHT.0 + RIGHT.2 - 50.0} y={RIGHT.1 + 126.0} text-anchor="end" font-family={MONO} font-weight={W_MONO} font-size="22" fill={MUTED}>"papers remembered"</text>

                // a small database cylinder
                <ellipse cx={RIGHT.0 + RIGHT.2 / 2.0} cy={RIGHT.1 + 205.0} rx="315" ry="50" fill="#e8ddca" stroke={SOFT} stroke-width="1.4" />
                <rect x={RIGHT.0 + 45.0} y={RIGHT.1 + 205.0} width="700" height="230" fill="#ece2d1" />
                <ellipse cx={RIGHT.0 + RIGHT.2 / 2.0} cy={RIGHT.1 + 435.0} rx="315" ry="50" fill="#e8ddca" stroke={SOFT} stroke-width="1.4" />
                <ellipse cx={RIGHT.0 + RIGHT.2 / 2.0} cy={RIGHT.1 + 205.0} rx="315" ry="50" fill="#f7f0e2" stroke={SOFT} stroke-width="1.4" />

                // two columns of remembered IDs
                <g transform={format!("translate({} 0)", RIGHT.0 + 50.0)}>{db_rows}</g>
                <g transform={format!("translate({} 0)", RIGHT.0 + 380.0)}>
                    <g opacity={enter(&frame, 2.2)}>
                        <circle cx="26" cy="540" r="6" fill={GREEN} />
                        <text x="48" y="549" font-family={MONO} font-weight={W_MONO} font-size="24" fill={INK}>"2610.04286"</text>
                    </g>
                    <g opacity={enter(&frame, 2.35)} transform={Transform::translate(0, 36.0)}>
                        <circle cx="26" cy="540" r="6" fill={GREEN} />
                        <text x="48" y="549" font-family={MONO} font-weight={W_MONO} font-size="24" fill={INK}>"2610.06851"</text>
                    </g>
                    <g opacity={enter(&frame, 2.5)} transform={Transform::translate(0, 72.0)}>
                        <circle cx="26" cy="540" r="6" fill={GREEN} />
                        <text x="48" y="549" font-family={MONO} font-weight={W_MONO} font-size="24" fill={INK}>"2610.06844"</text>
                    </g>
                </g>

                <text x={RIGHT.0 + 50.0} y={RIGHT.1 + 548.0} font-family={MONO} font-weight={W_MONO} font-size="24" fill={MUTED} opacity={enter(&frame, 2.7)}>"… and the rest of the digest."</text>
                <text x={RIGHT.0 + 50.0} y={RIGHT.1 + 578.0} font-family={MONO} font-weight={W_MONO} font-size="26" fill={ACCENT} opacity={enter(&frame, 6.8)}>"same ID next run → skipped"</text>
            </g>
        </g>)
    }
}
