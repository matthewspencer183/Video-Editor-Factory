import React from 'react';
import {interpolate, useCurrentFrame, Easing} from 'remotion';

/**
 * Hiệu ứng vào cảnh cho phụ đề/đồ họa (đo từ video mẫu):
 * mờ dần + trồi lên nhẹ ~ 4 khung (0.13s), không nảy, không xoay.
 * Bọc NGOÀI các phần tử Interactive.* để vẫn kéo thả/sửa chữ được trong Studio.
 * Phải nằm TRONG <Sequence> để frame tính từ lúc bắt đầu cụm.
 */
export const Pop: React.FC<{
  children: React.ReactNode;
  frames?: number;
  rise?: number;
  outFrames?: number;
  durationInFrames?: number;
}> = ({children, frames = 4, rise = 18, outFrames = 3, durationInFrames}) => {
  const f = useCurrentFrame();
  // frames = 0 → hiện ngay từ khung đầu (thẻ tên của video mẫu có mặt từ 0.00s)
  const inT =
    frames <= 0
      ? 1
      : interpolate(f, [0, frames], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.out(Easing.cubic),
        });
  const outT =
    durationInFrames === undefined || outFrames <= 0
      ? 1
      : interpolate(f, [durationInFrames - outFrames, durationInFrames], [1, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        });
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        opacity: inT * outT,
        transform: `translateY(${(1 - inT) * rise}px)`,
      }}
    >
      {children}
    </div>
  );
};
