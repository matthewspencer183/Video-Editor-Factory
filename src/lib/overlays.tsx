import React from 'react';
import {AbsoluteFill, Easing, OffthreadVideo, interpolate, random, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

/**
 * THƯ VIỆN LỚP PHỦ (overlay) – đặt TRÊN hình chính, dưới phụ đề/logo. Thuần CSS/SVG, chạy Studio + render headless.
 * Mọi hiệu ứng là hàm của khung (không CSS animation). Dùng trong <Sequence> để giới hạn thời gian.
 *   <Vignette /> <FilmGrain /> <GradientScrim position="bottom" /> <ColorWash preset="tealOrange" /> <LightSweep /> <Bokeh /> <Dust />
 *   <BlendVideo src="p/…/overlay_leak.mp4" blend="screen" />   // footage lớp phủ có sẵn (nền đen) trộn screen
 *   <TextBehindSubject cutoutSrc="p/…/cutout.webm" cutoutTrimBefore={0} behind={<Chữ />} />   // chữ nằm SAU người (cần video tách nền)
 *   <SafeZoneGuide />   // chỉ để canh bố cục khi dựng, nhớ gỡ trước khi render
 * Quy ước Brand: lớp phủ nhẹ (vignette ≤0.25, grain ≤0.06, scrim ≤0.35); không che mặt; không dùng màu rực ngoài bảng màu.
 */

const clampOpt = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** Tối dần ở bốn góc, hướng mắt vào giữa. */
export const Vignette: React.FC<{strength?: number; size?: number}> = ({strength = 0.25, size = 62}) => (
  <AbsoluteFill style={{pointerEvents: 'none', background: `radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) ${size}%, rgba(0,0,0,${strength}) 100%)`}} />
);

/** Hạt phim: nhiễu SVG đổi seed mỗi `step` khung (≈ 12 hình/giây cho cảm giác phim). */
export const FilmGrain: React.FC<{opacity?: number; step?: number; size?: number}> = ({opacity = 0.05, step = 2, size = 220}) => {
  const f = useCurrentFrame();
  const seed = Math.floor(f / step) % 97;
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='${size}' height='${size}'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' seed='${seed}' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>`;
  return <AbsoluteFill style={{pointerEvents: 'none', opacity, mixBlendMode: 'overlay', backgroundImage: `url("data:image/svg+xml;utf8,${svg}")`, backgroundSize: `${size}px ${size}px`}} />;
};

/** Dải tối mềm ở đáy/đầu khung để chữ trắng đọc rõ (thay cho hộp đen). */
export const GradientScrim: React.FC<{position?: 'bottom' | 'top'; height?: number; opacity?: number; color?: string}> = ({position = 'bottom', height = 45, opacity = 0.35, color = '0,0,0'}) => (
  <AbsoluteFill style={{pointerEvents: 'none', background: `linear-gradient(${position === 'bottom' ? '0deg' : '180deg'}, rgba(${color},${opacity}) 0%, rgba(${color},0) ${height}%)`}} />
);

const PRESETS = {
  tealOrange: ['rgba(0,128,160,0.55)', 'rgba(255,140,50,0.45)'],
  warmFilm: ['rgba(255,170,90,0.5)', 'rgba(120,40,20,0.35)'],
  coolClinic: ['rgba(120,190,255,0.45)', 'rgba(255,255,255,0.15)'],
  rose: ['rgba(255,120,160,0.45)', 'rgba(255,210,150,0.3)'],
  mono: ['rgba(0,0,0,0.5)', 'rgba(255,255,255,0.2)'],
} as const;
/** Phủ màu hai tông (blend soft-light) để đổi không khí/ đồng bộ màu. */
export const ColorWash: React.FC<{preset?: keyof typeof PRESETS; opacity?: number; blend?: React.CSSProperties['mixBlendMode']}> = ({preset = 'warmFilm', opacity = 0.5, blend = 'soft-light'}) => {
  const [a, b] = PRESETS[preset];
  return <AbsoluteFill style={{pointerEvents: 'none', opacity, mixBlendMode: blend, background: `linear-gradient(160deg, ${a}, ${b})`}} />;
};

/** Vệt sáng chéo quét qua (bóng loáng/ khoảnh khắc nhấn). `at` = khung bắt đầu, `dur` = số khung quét. */
export const LightSweep: React.FC<{at?: number; dur?: number; angle?: number; opacity?: number}> = ({at = 0, dur = 40, angle = 18, opacity = 0.55}) => {
  const f = useCurrentFrame();
  const t = interpolate(f, [at, at + dur], [-40, 140], {...clampOpt, easing: Easing.inOut(Easing.cubic)});
  const vis = f >= at && f <= at + dur ? 1 : 0;
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'screen', opacity: vis * opacity, background: `linear-gradient(${90 + angle}deg, rgba(255,255,255,0) ${t - 12}%, rgba(255,255,255,0.9) ${t}%, rgba(255,255,255,0) ${t + 12}%)`}} />
  );
};

/** Đốm sáng bokeh trôi chậm (xác định theo seed, không Math.random). */
export const Bokeh: React.FC<{count?: number; seed?: string; color?: string; opacity?: number; speed?: number}> = ({count = 14, seed = 'bokeh', color = '255,236,200', opacity = 0.35, speed = 0.4}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'screen'}}>
      {Array.from({length: count}, (_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const size = 60 + r('s') * 190;
        const x = (r('x') * (width + 200) + f * speed * (0.4 + r('v'))) % (width + 200) - 100;
        const y = r('y') * height + Math.sin(f / 40 + i) * 18;
        const o = opacity * (0.35 + 0.65 * r('o')) * (0.75 + 0.25 * Math.sin(f / 30 + i));
        return <div key={i} style={{position: 'absolute', left: x - size / 2, top: y - size / 2, width: size, height: size, borderRadius: '50%', background: `radial-gradient(circle, rgba(${color},${o}) 0%, rgba(${color},${o * 0.5}) 55%, rgba(${color},0) 72%)`, filter: 'blur(6px)'}} />;
      })}
    </AbsoluteFill>
  );
};

/** Bụi/ hạt nhỏ lơ lửng trong ánh sáng. */
export const Dust: React.FC<{count?: number; seed?: string; opacity?: number}> = ({count = 40, seed = 'dust', opacity = 0.5}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'screen'}}>
      {Array.from({length: count}, (_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const x = (r('x') * width + Math.sin(f / 50 + i * 3) * 24 + width) % width;
        const y = (r('y') * height - f * (0.3 + r('v') * 0.8) + height * 4) % height;
        const s = 2 + r('s') * 5;
        return <div key={i} style={{position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: '50%', background: `rgba(255,255,255,${opacity * (0.3 + 0.7 * r('o'))})`, filter: `blur(${r('b') * 1.2}px)`}} />;
      })}
    </AbsoluteFill>
  );
};

/** Footage lớp phủ có nền đen (light leak, bụi, hạt phim, khói) trộn bằng screen/ add. Tải footage miễn phí bằng scripts/asset_search.py (Pixabay/Pexels). */
export const BlendVideo: React.FC<{src: string; trimBefore?: number; blend?: 'screen' | 'lighten' | 'plus-lighter' | 'overlay'; opacity?: number; fadeIn?: number}> = ({src, trimBefore = 0, blend = 'screen', opacity = 0.8, fadeIn = 6}) => {
  const f = useCurrentFrame();
  const o = opacity * interpolate(f, [0, fadeIn], [0, 1], clampOpt);
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: blend, opacity: o}}>
      <OffthreadVideo src={staticFile(src)} trimBefore={trimBefore} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    </AbsoluteFill>
  );
};

/**
 * CHỮ/ĐỒ HỌA NẰM SAU NGƯỜI: lớp 1 = `behind` (chữ, hình), lớp 2 = người đã tách nền (WebM VP9 alpha tạo bằng scripts/remove_bg.py) đè lên trên.
 * Đặt TRÊN video nền (video gốc ở dưới). `cutoutTrimBefore` = khung bắt đầu trong file cutout. Mặt nạ và video gốc phải cùng căn khung.
 */
export const TextBehindSubject: React.FC<{cutoutSrc: string; cutoutTrimBefore?: number; behind: React.ReactNode; scale?: number; origin?: string}> = ({cutoutSrc, cutoutTrimBefore = 0, behind, scale = 1, origin = '50% 50%'}) => (
  <AbsoluteFill style={{pointerEvents: 'none'}}>
    <AbsoluteFill>{behind}</AbsoluteFill>
    <AbsoluteFill style={{scale, transformOrigin: origin}}>
      <OffthreadVideo src={staticFile(cutoutSrc)} trimBefore={cutoutTrimBefore} transparent muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    </AbsoluteFill>
  </AbsoluteFill>
);

/** Khung canh bố cục: vùng an toàn của Reels/TikTok/Shorts (UI che phía trên ~150px, phía dưới ~420px, bên phải ~120px). Chỉ dùng khi dựng. */
export const SafeZoneGuide: React.FC = () => (
  <AbsoluteFill style={{pointerEvents: 'none'}}>
    <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 150, background: 'rgba(255,0,0,0.18)'}} />
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 420, background: 'rgba(255,0,0,0.18)'}} />
    <div style={{position: 'absolute', right: 0, top: 150, bottom: 420, width: 120, background: 'rgba(255,160,0,0.15)'}} />
  </AbsoluteFill>
);
