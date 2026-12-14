import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

export type TitleCardProps = {title: string; subtitle: string; from: string; to: string};
export const titleCardDefaults: TitleCardProps = {
  title: 'Video Editor Factory',
  subtitle: 'Dựng video từ code',
  from: '#6d28d9',
  to: '#10b981',
};

export const TitleCard: React.FC<TitleCardProps> = ({title, subtitle, from, to}) => {
  const f = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const pop = spring({frame: f, fps, config: {damping: 12}});
  const sub = interpolate(f, [18, 40], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const out = interpolate(f, [durationInFrames - 10, durationInFrames], [1, 0], {extrapolateLeft: 'clamp'});
  const angle = 160 + f * 0.8;
  return (
    <AbsoluteFill style={{background: `linear-gradient(${angle}deg, ${from}, ${to})`, justifyContent: 'center', alignItems: 'center', opacity: out}}>
      <div style={{textAlign: 'center', padding: 80, fontFamily: 'Inter, Arial, sans-serif', color: '#fff'}}>
        <div style={{fontSize: 110, fontWeight: 900, lineHeight: 1.1, transform: `scale(${0.6 + 0.4 * pop})`, opacity: pop}}>{title}</div>
        <div style={{fontSize: 52, marginTop: 40, opacity: sub, transform: `translateY(${(1 - sub) * 30}px)`}}>{subtitle}</div>
      </div>
    </AbsoluteFill>
  );
};
