import React from 'react';
import {AbsoluteFill, interpolate} from 'remotion';
import type {TransitionPresentation, TransitionPresentationComponentProps} from '@remotion/transitions';

/**
 * THƯ VIỆN CHUYỂN CẢNH CINEMATIC (thuần CSS, chạy được cả trong Studio lẫn render headless; không cần WebGL).
 * Dùng với <TransitionSeries> của @remotion/transitions:
 *
 *   <TransitionSeries.Transition presentation={whipPan({direction: 'left'})} timing={linearTiming({durationInFrames: 12})} />
 *
 * Quy ước: cảnh VÀO ("entering") nằm trên, cảnh RA ("exiting") nằm dưới; `presentationProgress` 0→1.
 * Mỗi hàm trả về một presentation; registry `CINEMATIC` ở cuối file liệt kê tên, mô tả, thời lượng khuyên dùng (khung 30fps) và mức phù hợp Brand.
 * Hạn chế Brand (xem skill brand-video-style): chỉ dùng cắt cứng, mờ dần, dip trắng/đen khi vào-ra B-roll/thẻ cuối; các hiệu ứng mạnh (glitch, spin, whip) dành cho video quảng cáo/teaser khác.
 */

type P = TransitionPresentationComponentProps<Record<string, unknown>>;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const easeInOut = (t: number) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);

const make = <T extends Record<string, unknown>>(component: React.FC<P>, props: T): TransitionPresentation<T> => ({
  component: component as unknown as TransitionPresentation<T>['component'],
  props,
});

// ── 1. DIP TO COLOR: mờ về đen/trắng/màu rồi hiện cảnh mới (kinh điển, dùng cho đổi ý/đổi chương, ra thẻ cuối) ──
const DipComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const color = (passedProps.color as string) ?? '#000000';
  const hold = (passedProps.hold as number) ?? 0.0; // phần giữa giữ kín màu (0–0.4)
  if (presentationDirection === 'exiting') return <AbsoluteFill>{children}</AbsoluteFill>;
  const a = 0.5 - hold / 2;
  const b = 0.5 + hold / 2;
  const cover = p < a ? easeInOut(p / a) : p > b ? easeInOut((1 - p) / (1 - b)) : 1;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: p >= 0.5 ? 1 : 0}}>{children}</AbsoluteFill>
      <AbsoluteFill style={{backgroundColor: color, opacity: cover}} />
    </AbsoluteFill>
  );
};
export const dipToColor = (props: {color?: string; hold?: number} = {}) => make(DipComp, props);
export const dipToBlack = () => dipToColor({color: '#000000'});
export const dipToWhite = () => dipToColor({color: '#FFFFFF'});

// ── 2. FLASH: chớp trắng rất nhanh (cắt theo nhịp nhạc/beat), đỉnh sáng ở giữa ──
const FlashComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const color = (passedProps.color as string) ?? '#FFFFFF';
  if (presentationDirection === 'exiting') return <AbsoluteFill>{children}</AbsoluteFill>;
  const spike = Math.exp(-Math.pow((p - 0.5) / 0.18, 2));
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: p >= 0.5 ? 1 : 0}}>{children}</AbsoluteFill>
      <AbsoluteFill style={{backgroundColor: color, opacity: spike}} />
    </AbsoluteFill>
  );
};
export const flash = (props: {color?: string} = {}) => make(FlashComp, props);

// ── 3. WHIP PAN: lia máy ngang/dọc, nhòe chuyển động (blur theo vận tốc) ──
type Dir = 'left' | 'right' | 'up' | 'down';
const WhipComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const dir = (passedProps.direction as Dir) ?? 'left';
  const maxBlur = (passedProps.blur as number) ?? 38;
  const t = easeInOut(p);
  const entering = presentationDirection === 'entering';
  const sign = dir === 'left' || dir === 'up' ? -1 : 1; // 'left': cảnh mới đến từ phải, đẩy cảnh cũ sang trái
  const horizontal = dir === 'left' || dir === 'right';
  // cảnh RA trượt 0 → sign*100%, cảnh VÀO trượt -sign*100% → 0
  const off = entering ? -sign * (1 - t) * 100 : sign * t * 100;
  const speed = Math.sin(Math.PI * p); // nhòe mạnh nhất giữa chừng
  const tf = horizontal ? `translateX(${off}%)` : `translateY(${off}%)`;
  return (
    <AbsoluteFill style={{transform: tf, filter: `blur(${(speed * maxBlur).toFixed(2)}px)`}}>{children}</AbsoluteFill>
  );
};
export const whipPan = (props: {direction?: Dir; blur?: number} = {}) => make(WhipComp, props);

// ── 4. ZOOM PUNCH (cross zoom): cảnh cũ phóng vào + nhòe + mờ, cảnh mới từ nhỏ phóng ra đúng cỡ ──
const ZoomPunchComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const strength = (passedProps.strength as number) ?? 0.35;
  const entering = presentationDirection === 'entering';
  const t = easeInOut(p);
  const scale = entering ? lerp(1 - strength, 1, easeOut(p)) : lerp(1, 1 + strength, t);
  const blur = Math.sin(Math.PI * p) * 16;
  const opacity = entering ? interpolate(p, [0.25, 0.75], [0, 1], clamp) : interpolate(p, [0.25, 0.75], [1, 0], clamp);
  return <AbsoluteFill style={{transform: `scale(${scale})`, opacity, filter: `blur(${blur.toFixed(2)}px)`}}>{children}</AbsoluteFill>;
};
export const zoomPunch = (props: {strength?: number} = {}) => make(ZoomPunchComp, props);

// ── 5. DOLLY REVEAL: cảnh mới từ gần (phóng 1.35) lùi ra đúng cỡ, cảnh cũ lùi nhẹ (cảm giác đẩy máy xuyên cảnh) ──
const DollyComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const amount = (passedProps.amount as number) ?? 0.3;
  const entering = presentationDirection === 'entering';
  if (!entering) return <AbsoluteFill style={{transform: `scale(${lerp(1, 1 + amount / 3, easeInOut(p))})`}}>{children}</AbsoluteFill>;
  return (
    <AbsoluteFill style={{transform: `scale(${lerp(1 + amount, 1, easeOut(p))})`, opacity: interpolate(p, [0, 0.45], [0, 1], clamp), filter: `blur(${((1 - p) * 10).toFixed(2)}px)`}}>
      {children}
    </AbsoluteFill>
  );
};
export const dollyReveal = (props: {amount?: number} = {}) => make(DollyComp, props);

// ── 6. LIGHT LEAK: vệt sáng ấm quét ngang (blend screen) che mối cắt; vẻ phim analog ──
const LeakComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const hue = (passedProps.hue as number) ?? 28; // cam ấm
  if (presentationDirection === 'exiting') return <AbsoluteFill>{children}</AbsoluteFill>;
  const peak = Math.sin(Math.PI * p);
  const x = lerp(-30, 130, p);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: interpolate(p, [0.35, 0.65], [0, 1], clamp)}}>{children}</AbsoluteFill>
      <AbsoluteFill
        style={{
          mixBlendMode: 'screen',
          opacity: Math.min(1, peak * 1.25),
          background: `radial-gradient(60% 45% at ${x}% 38%, hsla(${hue},100%,62%,0.95) 0%, hsla(${hue + 14},100%,55%,0.55) 38%, hsla(${hue - 14},100%,50%,0) 72%), radial-gradient(45% 60% at ${x - 25}% 70%, hsla(${hue - 20},100%,55%,0.6) 0%, hsla(${hue - 20},100%,50%,0) 70%)`,
        }}
      />
    </AbsoluteFill>
  );
};
export const lightLeak = (props: {hue?: number} = {}) => make(LeakComp, props);

// ── 7. FILM BURN: cháy phim – nền cam/vàng bùng lên rồi tàn, kèm hạt ──
const BurnComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p}) => {
  if (presentationDirection === 'exiting') return <AbsoluteFill>{children}</AbsoluteFill>;
  const burn = Math.sin(Math.PI * Math.min(1, p * 1.0));
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: interpolate(p, [0.4, 0.6], [0, 1], clamp)}}>{children}</AbsoluteFill>
      <AbsoluteFill
        style={{
          mixBlendMode: 'screen',
          opacity: burn,
          background: 'radial-gradient(120% 90% at 50% 45%, rgba(255,214,120,1) 0%, rgba(255,120,30,0.9) 38%, rgba(190,40,0,0.55) 70%, rgba(60,0,0,0) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
export const filmBurnCss = () => make(BurnComp, {});

// ── 8. IRIS MỞ: cảnh mới nở từ tâm (vòng tròn) – dùng khi lấy nét vào chi tiết ──
const IrisComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const cx = (passedProps.cx as number) ?? 50;
  const cy = (passedProps.cy as number) ?? 50;
  if (presentationDirection === 'exiting') return <AbsoluteFill>{children}</AbsoluteFill>;
  const r = easeInOut(p) * 150; // % theo đường chéo
  return <AbsoluteFill style={{clipPath: `circle(${r}% at ${cx}% ${cy}%)`}}>{children}</AbsoluteFill>;
};
export const irisOpen = (props: {cx?: number; cy?: number} = {}) => make(IrisComp, props);

// ── 9. SPIN ZOOM: xoay nhẹ + phóng + nhòe (năng lượng cao: teaser, nhạc beat) ──
const SpinComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const deg = (passedProps.degrees as number) ?? 12;
  const entering = presentationDirection === 'entering';
  const t = easeInOut(p);
  const rot = entering ? lerp(-deg, 0, t) : lerp(0, deg, t);
  const scale = entering ? lerp(1.25, 1, t) : lerp(1, 1.25, t);
  return (
    <AbsoluteFill
      style={{
        transform: `rotate(${rot}deg) scale(${scale})`,
        opacity: entering ? interpolate(p, [0.3, 0.7], [0, 1], clamp) : interpolate(p, [0.3, 0.7], [1, 0], clamp),
        filter: `blur(${(Math.sin(Math.PI * p) * 12).toFixed(2)}px)`,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
export const spinZoom = (props: {degrees?: number} = {}) => make(SpinComp, props);

// ── 10. GLITCH / RGB SPLIT: tách kênh màu + rung ngang vài khung (KHÔNG dùng cho Brand; hợp tech/teaser) ──
const GlitchComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p}) => {
  const entering = presentationDirection === 'entering';
  const rnd = (n: number) => {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  };
  const frame = Math.floor(p * 24);
  const shake = (rnd(frame) - 0.5) * 60 * Math.sin(Math.PI * p);
  const slice = Math.floor(rnd(frame + 9) * 70);
  const visible = entering ? p >= 0.5 : p < 0.5;
  if (!visible) return null;
  const split = Math.sin(Math.PI * p) * 14;
  return (
    <AbsoluteFill style={{transform: `translateX(${shake}px)`, filter: `drop-shadow(${split}px 0 0 rgba(255,0,60,0.55)) drop-shadow(${-split}px 0 0 rgba(0,200,255,0.55))`, clipPath: `inset(${slice}% 0 ${Math.max(0, 40 - slice)}% 0)`}}>
      <AbsoluteFill style={{clipPath: 'none'}}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};
export const glitch = () => make(GlitchComp, {});

// ── 11. SLIDE ĐẨY có đổ bóng (push) – giống pushCut nhưng thuần CSS ──
const PushComp: React.FC<P> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const dir = (passedProps.direction as Dir) ?? 'left';
  const entering = presentationDirection === 'entering';
  const t = easeInOut(p);
  const sign = dir === 'left' || dir === 'up' ? -1 : 1;
  const horizontal = dir === 'left' || dir === 'right';
  const off = entering ? -sign * (1 - t) * 100 : sign * t * 38; // cảnh cũ trượt chậm hơn (parallax)
  const tf = horizontal ? `translateX(${off}%)` : `translateY(${off}%)`;
  return (
    <AbsoluteFill style={{transform: tf, boxShadow: entering ? '0 0 120px rgba(0,0,0,0.45)' : undefined, filter: entering ? undefined : `brightness(${lerp(1, 0.6, t)})`}}>
      {children}
    </AbsoluteFill>
  );
};
export const pushParallax = (props: {direction?: Dir} = {}) => make(PushComp, props);

// ── 12. LETTERBOX: thanh đen điện ảnh 2.39:1 trượt vào/ra (lớp phủ, không phải presentation) ──
export const LetterboxBars: React.FC<{progress: number; ratio?: number}> = ({progress, ratio = 2.39}) => {
  const bar = Math.max(0, (1 - 1080 / ratio / 1920) * 50); // % chiều cao mỗi thanh (khung dọc 1080×1920)
  const h = bar * easeInOut(Math.min(1, Math.max(0, progress)));
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: `${h}%`, backgroundColor: '#000'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: `${h}%`, backgroundColor: '#000'}} />
    </AbsoluteFill>
  );
};

/** Registry: tên → mô tả, khung khuyên dùng (30fps), mức phù hợp Brand (ok = dùng được; dè dặt = chỉ khi vào/ra B-roll, thẻ cuối; không = bỏ). */
export const CINEMATIC = {
  dipToBlack: {fn: dipToBlack, frames: 14, brand: 'dè dặt', note: 'Mờ về đen rồi hiện cảnh mới – đổi chương, trước thẻ cuối.'},
  dipToWhite: {fn: dipToWhite, frames: 12, brand: 'ok', note: 'Mờ trắng nhẹ – hợp thẩm mỹ/da sáng, trước thẻ cuối Brand.'},
  flash: {fn: flash, frames: 6, brand: 'dè dặt', note: 'Chớp trắng theo beat – chuyển ý nhanh.'},
  whipPan: {fn: whipPan, frames: 10, brand: 'không', note: 'Lia máy nhòe ngang/dọc – quảng cáo, vlog năng lượng cao.'},
  zoomPunch: {fn: zoomPunch, frames: 12, brand: 'dè dặt', note: 'Phóng xuyên cảnh (cross zoom) – nhấn ý mạnh.'},
  dollyReveal: {fn: dollyReveal, frames: 18, brand: 'ok', note: 'Cảnh mới lùi ra từ gần – hé lộ, vào B-roll chi tiết.'},
  lightLeak: {fn: lightLeak, frames: 20, brand: 'ok', note: 'Vệt sáng ấm quét ngang – phim analog, cảm xúc.'},
  filmBurnCss: {fn: filmBurnCss, frames: 18, brand: 'không', note: 'Cháy phim – hồi tưởng, kịch tính.'},
  irisOpen: {fn: irisOpen, frames: 16, brand: 'ok', note: 'Vòng tròn nở từ tâm – lấy nét vào chi tiết (soi da, sản phẩm).'},
  spinZoom: {fn: spinZoom, frames: 10, brand: 'không', note: 'Xoay + phóng – teaser/nhạc beat.'},
  glitch: {fn: glitch, frames: 8, brand: 'không', note: 'RGB split + rung – tech/gaming.'},
  pushParallax: {fn: pushParallax, frames: 14, brand: 'dè dặt', note: 'Đẩy ngang có parallax + bóng – chuyển slide/chương.'},
} as const;
