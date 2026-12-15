//! A short visual walkthrough of workflow-agent, rendered with fframes.
//!
//! Five scenes explain the problem, the output, the agent loop, the two kinds
//! of memory, and the command that runs it. The visual language is editorial:
//! warm paper, ink, one vermilion accent.

mod scenes;
mod theme;

pub use theme::*;
use fframes::{
    AudioMap, Color, Duration, FFramesContext, Frame, Scene, Scenes, Svgr, Video,
    include_media_dir,
};
use scenes::{DigestScene, HookScene, LoopScene, MemoryScene, RunScene};

include_media_dir!(pub struct WorkflowAgentDemoMedia, "media");

pub const WIDTH: usize = 1920;
pub const HEIGHT: usize = 1080;
pub const MARGIN: f32 = 150.0;

pub const HOOK_SECONDS: f32 = 4.8;
pub const DIGEST_SECONDS: f32 = 8.0;
pub const LOOP_SECONDS: f32 = 13.2;
pub const MEMORY_SECONDS: f32 = 10.0;
pub const RUN_SECONDS: f32 = 8.5;

/// Cross-fade window shared by every scene.
pub const OVERLAP: f32 = 0.38;

pub const TOTAL_SECONDS: f32 =
    HOOK_SECONDS + DIGEST_SECONDS + LOOP_SECONDS + MEMORY_SECONDS + RUN_SECONDS;

pub struct WorkflowAgentDemoVideo<'a> {
    pub media: &'a WorkflowAgentDemoMedia,
    hook: HookScene,
    digest: DigestScene,
    loop_scene: LoopScene,
    memory: MemoryScene,
    run: RunScene,
}

impl<'a> WorkflowAgentDemoVideo<'a> {
    pub fn new(media: &'a WorkflowAgentDemoMedia) -> Self {
        Self {
            media,
            hook: HookScene,
            digest: DigestScene,
            loop_scene: LoopScene,
            memory: MemoryScene,
            run: RunScene,
        }
    }
}

impl std::fmt::Debug for WorkflowAgentDemoVideo<'_> {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("WorkflowAgentDemoVideo").finish()
    }
}

impl Video for WorkflowAgentDemoVideo<'_> {
    const FPS: usize = 30;
    const WIDTH: usize = WIDTH;
    const HEIGHT: usize = HEIGHT;
    const BACKGROUND_COLOR: Color = Color::hex(PAPER);

    fn duration(&self) -> Duration<'_> {
        Duration::Auto
    }

    fn audio(&self) -> AudioMap<'_> {
        // Silent by design: the demo is meant to autoplay in a README.
        AudioMap::none()
    }

    fn define_scenes(&self) -> Scenes<'_> {
        Scenes::from(vec![
            &self.hook as &dyn Scene,
            &self.digest,
            &self.loop_scene,
            &self.memory,
            &self.run,
        ])
    }

    fn render_frame<'a>(&'a self, frame: Frame, ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
        let elapsed = frame.seconds().clamp(0.0, TOTAL_SECONDS);
        let progress = (elapsed / TOTAL_SECONDS * 1600.0).max(0.5);
        let total_seconds = TOTAL_SECONDS as usize;
        let timecode = format!(
            "0:{:02} / 0:{:02}",
            elapsed as usize,
            total_seconds
        );

        fframes::svgr!(
            <svg xmlns="http://www.w3.org/2000/svg" width={WIDTH} height={HEIGHT} viewBox="0 0 1920 1080">
                <defs>
                    <pattern id="dotgrid" width="32" height="32" patternUnits="userSpaceOnUse">
                        <circle cx="1" cy="1" r="0.9" fill="#d9cfbc" opacity="0.55" />
                    </pattern>
                </defs>
                <rect width="1920" height="1080" fill={PAPER} />
                <rect width="1920" height="1080" fill="url(#dotgrid)" opacity="0.42" />
                {ctx.render_scenes(&frame)}
                <g font-family={SANS} font-weight={W_SANS} fill={INK}>
                    <rect x={MARGIN} y="68" width="10" height="10" fill={ACCENT} />
                    <text x={MARGIN + 24.0} y="82" font-size="24" letter-spacing="1.2">"workflow-agent"</text>
                    <text x="1770" y="82" text-anchor="end" font-size="24" letter-spacing="1.8" fill={MUTED}>"A VISUAL WALKTHROUGH"</text>
                </g>
                <path d="M150 1006 H1770" stroke="#c9bda8" stroke-width="1.5" />
                <rect x="150" y="1005" width={progress} height="3" fill={ACCENT} />
                <g font-family={SANS} font-weight={W_SANS} fill={MUTED}>
                    <text x="150" y="1050" font-size="28" letter-spacing="1.4">"ARXIV TO DIGEST"</text>
                    <text x="1770" y="1050" text-anchor="end" font-size="28" letter-spacing="1.4">{timecode}</text>
                </g>
            </svg>
        )
    }
}
