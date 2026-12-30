//! Normalized crop coordinates, independent of the windowing backend.
pub(super) fn crop(image: [f32; 2], window: [f32; 2], focus: [f32; 2]) -> [f32; 4] {
    if image.into_iter().chain(window).any(|v| !v.is_finite() || v <= 0.0) {
        return [0.0, 0.0, 1.0, 1.0];
    }
    let relative = (window[0] / window[1]) / (image[0] / image[1]);
    let width = relative.min(1.0);
    let height = relative.recip().min(1.0);
    // Keep Teto's eyes away from the left library, even in a tall window.
    let x = (focus[0] - width * 0.73).clamp(0.0, 1.0 - width);
    let y = (focus[1] - height * 0.40).clamp(0.0, 1.0 - height);
    [x, y, x + width, y + height]
}

// Alpha of the artwork over a solid theme surface, not the alpha of UI text.
pub(super) fn opacity(intensity: u8, panel: bool, dark: bool) -> f32 {
    let cap = match (panel, dark) {
        (false, true) => 0.66,
        (false, false) => 0.42,
        (true, true) => 0.45,
        (true, false) => 0.30,
    };
    cap * f32::from(intensity.min(100)) / 100.0
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn teto_cover_never_stretches_or_loses_focus() {
        for (image, eye) in [
            ([1921., 819.], [0.755, 0.41]), ([1586., 992.], [0.74, 0.335]),
            ([3840., 2400.], [0.404, 0.45]), ([3508., 2480.], [0.50, 0.46])
        ] {
            for w in [460., 900., 1920., 2560., 4096.] {
                for h in [450., 720., 1200., 2160.] {
                    let [a,b,c,d] = crop(image, [w,h], eye);
                    assert!(a >= 0. && b >= 0. && c <= 1. && d <= 1.);
                    assert!(a <= eye[0] && eye[0] <= c && b <= eye[1] && eye[1] <= d);
                    let aspect = (c-a)*image[0]/((d-b)*image[1]);
                    assert!((aspect - w/h).abs() < 0.0001);
                }
            }
        }
    }
    #[test]
    fn teto_handles_zero_sized_surfaces() {
        assert_eq!(crop([500.,300.], [0.,0.], [0.4,0.4]), [0.,0.,1.,1.]);
    }
    #[test]
    fn teto_preserves_readability_limits() {
        for i in 0..=255 {
            assert!(opacity(i,true,true) <= opacity(i,false,true));
            assert!(opacity(i,false,false) <= 0.421);
            assert!(opacity(i,false,true) <= 0.661);
        }
        assert_eq!(opacity(0,false,true),0.);
        assert_eq!(opacity(255,true,false),opacity(100,true,false));
    }
}
