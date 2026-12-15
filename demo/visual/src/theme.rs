//! Shared visual language and motion helpers for the demo.

use fframes::{
    AnimateRuntimeInput, FFramesContext, FontQuery, Frame,
    animation::{AnimationRuntime, Easing},
};
use std::sync::LazyLock;

// --- Palette -----------------------------------------------------------------

pub const PAPER: &str = "#f3ede1";
pub const CARD: &str = "#fbf7ee";
pub const INK: &str = "#17130f";
pub const MUTED: &str = "#6d6255";
pub const SOFT: &str = "#d8cdb9";
pub const ACCENT: &str = "#cf4626";
pub const ACCENT_SOFT: &str = "#f0b7a7";
pub const BLUE: &str = "#2445a8";
pub const GREEN: &str = "#2f7d5b";
pub const GREEN_SOFT: &str = "#a8d6ba";
pub const DARK: &str = "#15120f";
pub const DARK_EDGE: &str = "#332d26";
pub const TERM_TEXT: &str = "#f4eee2";
pub const TERM_MUTED: &str = "#968c7e";

// --- Type --------------------------------------------------------------------

pub const SERIF: &str = "Instrument Serif";
pub const SANS: &str = "DM Sans";
pub const MONO: &str = "Space Mono";
pub const W_SERIF: u16 = 400;
pub const W_SANS: u16 = 500;
pub const W_MONO: u16 = 400;

// --- Motion ------------------------------------------------------------------

/// Entrances and short reveals.
pub static EASE_OUT: LazyLock<AnimationRuntime> =
    LazyLock::new(|| AnimationRuntime::new(0.55, &Easing::EaseOut));

/// Softer entrances for large blocks.
pub static EASE_OUT_SOFT: LazyLock<AnimationRuntime> =
    LazyLock::new(|| AnimationRuntime::new(0.9, &Easing::EaseOut));

/// Scene hand-off: the old scene clears first, then the new one draws in.
pub static EASE_OUT_FAST: LazyLock<AnimationRuntime> =
    LazyLock::new(|| AnimationRuntime::new(0.2, &Easing::EaseOut));

pub static EASE_IN_SCENE: LazyLock<AnimationRuntime> =
    LazyLock::new(|| AnimationRuntime::new(0.18, &Easing::EaseIn));

/// Exits.
pub static EASE_IN: LazyLock<AnimationRuntime> =
    LazyLock::new(|| AnimationRuntime::new(0.3, &Easing::EaseIn));

/// Travel along a connector.
pub static EASE_IN_OUT: LazyLock<AnimationRuntime> =
    LazyLock::new(|| AnimationRuntime::new(0.7, &Easing::EaseInOut));

pub static SPRING_SOFT: LazyLock<AnimationRuntime> = LazyLock::new(|| {
    AnimationRuntime::new(
        3.0,
        &Easing::Spring {
            mass: 1.0,
            stiffness: 160.0,
            damping: 18.0,
        },
    )
});

pub static SPRING_SNAPPY: LazyLock<AnimationRuntime> = LazyLock::new(|| {
    AnimationRuntime::new(
        3.0,
        &Easing::Spring {
            mass: 1.0,
            stiffness: 280.0,
            damping: 26.0,
        },
    )
});

fn animate(
    frame: &Frame,
    start: f32,
    from: f32,
    to: f32,
    runtime: &AnimationRuntime,
) -> f32 {
    frame.animate_runtime(AnimateRuntimeInput {
        on_second: start,
        from,
        to,
        animation_runtime: runtime,
    })
}

/// 0 to 1, ease-out. Use for opacity and short slides.
pub fn enter(frame: &Frame, start: f32) -> f32 {
    animate(frame, start, 0.0, 1.0, &EASE_OUT)
}

/// 0 to 1, slower ease-out. Use for large panels.
pub fn enter_soft(frame: &Frame, start: f32) -> f32 {
    animate(frame, start, 0.0, 1.0, &EASE_OUT_SOFT)
}

/// Scene fade-in, after the outgoing scene has cleared.
pub fn scene_in(frame: &Frame) -> f32 {
    animate(frame, 0.18, 0.0, 1.0, &EASE_OUT_FAST)
}

/// Scene fade-out, at the start of the overlap window.
pub fn scene_out(frame: &Frame, start: f32) -> f32 {
    animate(frame, start, 1.0, 0.0, &EASE_IN_SCENE)
}

/// 1 to 0, ease-in. Use for exits.
pub fn leave(frame: &Frame, start: f32) -> f32 {
    animate(frame, start, 1.0, 0.0, &EASE_IN)
}

/// Spring an element upwards into place. Returns the remaining y offset.
pub fn rise(frame: &Frame, start: f32, distance: f32) -> f32 {
    animate(frame, start, distance, 0.0, &SPRING_SOFT)
}

/// Spring an element horizontally into place. Returns the remaining x offset.
pub fn slide_x(frame: &Frame, start: f32, distance: f32) -> f32 {
    animate(frame, start, distance, 0.0, &SPRING_SNAPPY)
}

/// Progress of a travel animation, 0 to 1.
pub fn travel(frame: &Frame, start: f32) -> f32 {
    animate(frame, start, 0.0, 1.0, &EASE_IN_OUT)
}

/// An opacity window: fade in at `start`, fade out before `end`.
pub fn window(frame: &Frame, start: f32, end: f32) -> f32 {
    enter(frame, start) * (1.0 - leave(frame, end - 0.3))
}

/// Reveal `text` character by character from `start` at `cps` characters per second.
pub fn typed(text: &str, frame: &Frame, start: f32, cps: f32) -> String {
    let elapsed = (frame.seconds() - start).max(0.0);
    let count = (elapsed * cps).floor() as usize;
    text.chars().take(count).collect()
}

/// True while the cursor should be visible (blinks twice a second).
pub fn cursor_on(frame: &Frame) -> bool {
    (frame.seconds() * 2.0).floor() as i64 % 2 == 0
}

/// Advance width of one character in a monospace face.
pub fn mono_advance<'a>(
    frame: &mut Frame,
    ctx: &FFramesContext<'a, '_>,
    size: usize,
    weight: u16,
) -> f32 {
    let font = FontQuery {
        family: MONO,
        size,
        weight,
        ..Default::default()
    };
    frame.text_width(ctx, font, "M").unwrap_or(0) as f32
}

/// Measured width of a static string.
pub fn measure<'a>(
    frame: &mut Frame,
    ctx: &FFramesContext<'a, '_>,
    text: &'static str,
    family: &'static str,
    size: usize,
    weight: u16,
) -> f32 {
    let font = FontQuery {
        family,
        size,
        weight,
        ..Default::default()
    };
    frame.text_width(ctx, font, text).unwrap_or(0) as f32
}

/// Point at `p` (0..1) along a polyline.
pub fn point_on_path(points: &[(f32, f32)], p: f32) -> (f32, f32) {
    let p = p.clamp(0.0, 1.0);
    let lengths: Vec<f32> = points
        .windows(2)
        .map(|pair| {
            let dx = pair[1].0 - pair[0].0;
            let dy = pair[1].1 - pair[0].1;
            (dx * dx + dy * dy).sqrt()
        })
        .collect();
    let total: f32 = lengths.iter().sum();
    if total <= f32::EPSILON {
        return points[0];
    }

    let mut target = p * total;
    for (i, length) in lengths.iter().enumerate() {
        if target <= *length || i + 1 == lengths.len() {
            let local = if *length <= f32::EPSILON {
                0.0
            } else {
                (target / length).clamp(0.0, 1.0)
            };
            let (x1, y1) = points[i];
            let (x2, y2) = points[i + 1];
            return (x1 + (x2 - x1) * local, y1 + (y2 - y1) * local);
        }
        target -= length;
    }
    *points.last().unwrap()
}

/// A tiny paper-like shadow drawn as a hard offset, so it stays cheap and print-like.
pub fn hard_shadow(x: f32, y: f32, w: f32, h: f32, r: f32) -> fframes::Svgr<'static> {
    fframes::svgr!(<rect x={x + 8.0} y={y + 10.0} width={w} height={h} rx={r} fill="#d9ceba" />)
}
