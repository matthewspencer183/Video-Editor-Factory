import React from 'react';
import {AbsoluteFill, Easing, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

export type Scene = {text: string; sub?: string; secs: number; bg?: string; bg2?: string; fx?: string; image?: string};
export type DeckProps = {scenes: Scene[]; w: number; h: number};
export const FPS = 30;
export const deckDefaults: DeckProps = {
  w: 1080,
  h: 1920,
  scenes: [
    {text: 'Hook 3 giây đầu', sub: 'Giữ người xem lại', secs: 2.5, bg: '#3f1979', bg2: '#6be594', fx: 'pop'},
    {text: 'Ý chính', sub: 'Một ý cho mỗi cảnh', secs: 3, bg: '#0d0a16', bg2: '#7c3aed', fx: 'up'},
  ],
};
export const deckFrames = (s: Scene[]) => Math.max(30, Math.round(s.reduce((a, c) => a + c.secs, 0) * FPS));

const SceneView: React.FC<{s: Scene; w: number}> = ({s, w}) => {
  const f = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const k = spring({frame: f, fps, config: {damping: 13}});
  const fade = interpolate(f, [0, 6, durationInFrames - 6, durationInFrames], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const sub = interpolate(f, [12, 30], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const fx = s.fx || 'pop';
  const big = Math.round(w * 0.1);
  let style: React.CSSProperties = {};
  if (fx === 'pop') style = {transform: `scale(${0.5 + 0.5 * k})`, opacity: k};
  else if (fx === 'up') style = {transform: `translateY(${(1 - k) * 120}px)`, opacity: k};
  else if (fx === 'blur') style = {filter: `blur(${(1 - k) * 18}px)`, opacity: k};
  else if (fx === 'type') {
    const n = Math.floor(interpolate(f, [0, 24], [0, s.text.length], {extrapolateRight: 'clamp'}));
    return (
      <AbsoluteFill style={{background: `linear-gradient(${160 + f * 0.6}deg, ${s.bg || '#3f1979'}, ${s.bg2 || '#6be594'})`, justifyContent: 'center', alignItems: 'center', opacity: fade}}>
        <div style={{fontFamily: 'Inter, Arial, sans-serif', color: '#fff', fontWeight: 900, fontSize: big, textAlign: 'center', padding: 70}}>{s.text.slice(0, n)}▌</div>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{background: `linear-gradient(${160 + f * 0.6}deg, ${s.bg || '#3f1979'}, ${s.bg2 || '#6be594'})`, justifyContent: 'center', alignItems: 'center', opacity: fade}}>
      {s.image ? <AbsoluteFill style={{backgroundImage: `url(${s.image})`, backgroundSize: 'cover', opacity: 0.35}} /> : null}
      <div style={{textAlign: 'center', padding: 70, fontFamily: 'Inter, Arial, sans-serif', color: '#fff'}}>
        <div style={{fontSize: big, fontWeight: 900, lineHeight: 1.15, ...style}}>{s.text}</div>
        {s.sub ? <div style={{fontSize: Math.round(big * 0.45), marginTop: 36, opacity: sub, transform: `translateY(${(1 - sub) * 24}px)`}}>{s.sub}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

export const SceneDeck: React.FC<DeckProps> = ({scenes, w}) => {
  let at = 0;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {scenes.map((s, i) => {
        const d = Math.max(10, Math.round(s.secs * FPS));
        const from = at;
        at += d;
        return (
          <Sequence key={i} from={from} durationInFrames={d}>
            <SceneView s={s} w={w} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
