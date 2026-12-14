//! Scene 1: the problem. Papers keep arriving; the reader does not have to read them all.

use fframes::{Duration, FFramesContext, Frame, Scene, Svgr, Transform, animation::Easing};

use crate::{
    ACCENT, CARD, HOOK_SECONDS, INK, MUTED, SANS, SERIF, W_SANS, W_SERIF,
    theme::{enter, hard_shadow, rise, scene_out},
};

const CARD_W: f32 = 300.0;
const CARD_H: f32 = 400.0;

/// (x, y, rotation, entrance delay, title-bar widths)
const PAPERS: [(f32, f32, f32, f32, [f32; 3]); 7] = [
    (1090.0, 205.0, -11.0, 0.05, [190.0, 232.0, 150.0]),
    (1370.0, 175.0, 8.0, 0.16, [214.0, 178.0, 205.0]),
    (1225.0, 285.0, -4.0, 0.27, [170.0, 224.0, 188.0]),
    (1455.0, 330.0, 13.0, 0.38, [228.0, 194.0, 160.0]),
    (1095.0, 405.0, 6.0, 0.49, [205.0, 165.0, 230.0]),
    (1360.0, 455.0, -8.0, 0.60, [182.0, 228.0, 176.0]),
    (1220.0, 480.0, 2.0, 0.71, [222.0, 200.0, 145.0]),
];

#[derive(Debug)]
pub struct HookScene;

impl Scene for HookScene {
    fn duration(&self) -> Duration<'_> {
        Duration::Seconds(HOOK_SECONDS)
    }

    fn render_frame<'a>(&'a self, frame: Frame, _ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
        let cards: Vec<Svgr> = PAPERS
            .iter()
            .enumerate()
            .map(|(i, (x, y, rotation, start, bars))| {
                let drop = rise(&frame, *start, -820.0);
                let tab = if i == 2 { ACCENT } else { INK };
                fframes::svgr!(<g
                    opacity={enter(&frame, *start)}
                    transform={format!("translate({} {}) rotate({})", x, y + drop, rotation)}>
                    {hard_shadow(0.0, 0.0, CARD_W, CARD_H, 8.0)}
                    <rect width={CARD_W} height={CARD_H} rx="8" fill={CARD} stroke="#d2c5b0" stroke-width="1.5" />
                    <rect width="10" height={CARD_H} fill={tab} />
                    <rect x="36" y="46" width={bars[0]} height="16" rx="2" fill={INK} opacity="0.88" />
                    <rect x="36" y="74" width={bars[1]} height="16" rx="2" fill={INK} opacity="0.88" />
                    <rect x="36" y="102" width={bars[2]} height="16" rx="2" fill={INK} opacity="0.88" />
                    <rect x="36" y="158" width="224" height="8" rx="2" fill={MUTED} opacity="0.35" />
                    <rect x="36" y="178" width="182" height="8" rx="2" fill={MUTED} opacity="0.35" />
                    <rect x="36" y="198" width="206" height="8" rx="2" fill={MUTED} opacity="0.35" />
                    <circle cx={CARD_W - 34.0} cy={CARD_H - 32.0} r="9" fill={ACCENT} opacity="0.9" />
                </g>)
            })
            .collect();

        fframes::svgr!(<g opacity={scene_out(&frame, HOOK_SECONDS - crate::OVERLAP)}>
            {cards}

            <g
                opacity={enter(&frame, -0.6)}
                transform={Transform::translate(0, rise(&frame, -0.6, 100.0))}>
                <text x="150" y="425" font-family={SERIF} font-weight={W_SERIF} font-size="152" fill={INK}>"The papers"</text>
            </g>
            <g
                opacity={enter(&frame, -0.6)}
                transform={Transform::translate(0, rise(&frame, -0.6, 110.0))}>
                <text x="150" y="585" font-family={SERIF} font-weight={W_SERIF} font-size="152" font-style="italic" fill={ACCENT}>"don't stop."</text>
            </g>

            <path
                d="M154 638 H690"
                stroke={ACCENT}
                stroke-width="6"
                stroke-linecap="round"
                stroke-dasharray="536"
                stroke-dashoffset={536.0 * (1.0 - enter(&frame, 1.55))}
            />

            <g
                opacity={enter(&frame, 1.25)}
                transform={Transform::translate(0, rise(&frame, 1.25, 46.0))}
                font-family={SANS}
                font-weight={W_SANS}>
                <text x="154" y="718" font-size="40" fill={INK}>"A daily arXiv digest that remembers"</text>
                <text x="154" y="770" font-size="40" fill={INK}>"what it showed you."</text>
            </g>

            <g
                opacity={enter(&frame, 2.2)}
                transform="translate(1290 424) rotate(-14)">
                <g transform={frame.animate(fframes::timeline!(
                    at 2.2, animate Transform::scale(1.7) => Transform::scale(1.0),
                        Easing::Spring { mass: 1.0, stiffness: 280.0, damping: 18.0 },
                ))}>
                    <ellipse rx="152" ry="64" fill="none" stroke={ACCENT} stroke-width="5" />
                    <text x="0" y="20" text-anchor="middle" font-family={crate::MONO} font-size="58" letter-spacing="9" fill={ACCENT}>"DIGEST"</text>
                </g>
            </g>
        </g>)
    }
}
