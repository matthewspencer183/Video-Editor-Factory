import React from 'react';
import {Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

/**
 * POPUP ICON / HÌNH CẮT: icon SVG (tải bằng scripts/asset_search.py get iconify …) hoặc PNG đã tách nền (scripts/remove_bg.py) bật lên có nảy nhẹ,
 * nằm trong "huy hiệu" tròn/ bo góc hoặc trần, kèm nhãn chữ. Đặt trong <Sequence> (khung bên trong tính từ 0); `dur` = số khung của Sequence.
 * Hiện: phóng 0.6→1 bằng spring (nảy nhẹ) + mờ dần; ra: mờ 6 khung cuối. Không đổ khung trắng (quy ước thương hiệu): huy hiệu dùng quầng sáng mềm.
 *   <Sequence from={120} durationInFrames={75}><IconPopup src="p/example/asset" label="NANG TÓC" x={540} y={300} /></Sequence>
 * `tint` chỉ áp cho SVG đơn sắc (CSS mask); icon nhiều màu giữ nguyên (đặt tint="none").
 */
export const IconPopup: React.FC<{
  src: string;
  dur?: number;
  label?: string;
  x?: number;
  y?: number;
  size?: number;
  badge?: 'circle' | 'rounded' | 'none';
  tint?: string;
  badgeColor?: string;
  labelColor?: string;
}> = ({src, dur = 75, label, x = 540, y = 300, size = 220, badge = 'circle', tint = '#1E90FF', badgeColor = 'rgba(255,255,255,0.92)', labelColor = '#14303F'}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: f, fps, config: {damping: 11, stiffness: 150, mass: 0.7}});
  const scale = interpolate(s, [0, 1], [0.6, 1]);
  const inO = interpolate(f, [0, 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const outO = interpolate(f, [dur - 6, dur], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const badgeSize = size * 1.25;
  const isSvg = src.toLowerCase().endsWith('.svg') && tint !== 'none';
  const url = staticFile(src);
  return (
    <div style={{position: 'absolute', left: x - badgeSize / 2, top: y - badgeSize / 2, width: badgeSize, opacity: inO * outO, transform: `scale(${scale})`, transformOrigin: '50% 50%', display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
      <div
        style={{
          width: badgeSize,
          height: badgeSize,
          borderRadius: badge === 'circle' ? '50%' : badge === 'rounded' ? badgeSize * 0.26 : 0,
          background: badge === 'none' ? 'transparent' : badgeColor,
          boxShadow: badge === 'none' ? 'none' : '0 10px 34px rgba(20,48,63,0.28), 0 2px 8px rgba(20,48,63,0.18)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        {isSvg ? (
          <div style={{width: size, height: size, backgroundColor: tint, WebkitMaskImage: `url(${url})`, maskImage: `url(${url})`, WebkitMaskSize: 'contain', maskSize: 'contain', WebkitMaskRepeat: 'no-repeat', maskRepeat: 'no-repeat', WebkitMaskPosition: 'center', maskPosition: 'center'}} />
        ) : (
          <Img src={url} style={{width: size, height: size, objectFit: 'contain'}} />
        )}
      </div>
      {label ? (
        <div style={{marginTop: 16, fontFamily: 'Inter, sans-serif', fontWeight: 800, fontSize: 52, color: labelColor, textAlign: 'center', whiteSpace: 'nowrap', textShadow: '0 0 14px rgba(255,255,255,0.95), 0 0 4px rgba(255,255,255,0.9)'}}>{label}</div>
      ) : null}
    </div>
  );
};
