import React from 'react';
import {AbsoluteFill} from 'remotion';
import {loadFont} from '@remotion/google-fonts/Inter';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {slide} from '@remotion/transitions/slide';
import {wipe} from '@remotion/transitions/wipe';
import {clockWipe} from '@remotion/transitions/clock-wipe';
import {flip} from '@remotion/transitions/flip';
import {dipToBlack, dipToWhite, flash, whipPan, zoomPunch, dollyReveal, lightLeak, filmBurnCss, irisOpen, spinZoom, glitch, pushParallax} from '../../lib/cinematic';

loadFont('normal', {weights: ['800'], subsets: ['latin']});

/**
 * DEMO CHUYỂN CẢNH – khuôn mẫu để xem và chọn hiệu ứng. 1080×1920, 30fps. Mỗi cảnh 40 khung, chuyển cảnh 6–20 khung (xem CINEMATIC trong src/lib/cinematic.tsx).
 * Thay <Scene> bằng cảnh thật (OffthreadVideo…) khi dùng; giữ nguyên các <TransitionSeries.Transition>.
 */
const COLORS = ['#1E90FF', '#E03030', '#14303F', '#DACEBB', '#2B7A4B', '#7A3E9D', '#FFB000', '#0D1B2A', '#C2185B', '#00897B', '#5D4037', '#37474F', '#F4511E', '#3949AB'];
const Scene: React.FC<{label: string; i: number}> = ({label, i}) => (
  <AbsoluteFill style={{background: `linear-gradient(160deg, ${COLORS[i % COLORS.length]}, ${COLORS[(i + 3) % COLORS.length]})`, justifyContent: 'center', alignItems: 'center'}}>
    <div style={{fontFamily: 'Inter, sans-serif', fontWeight: 800, fontSize: 120, color: '#fff', textAlign: 'center', lineHeight: 1.1}}>{label}</div>
  </AbsoluteFill>
);

const T = (n: number) => linearTiming({durationInFrames: n});
export const DEMO_FRAMES_PER_SCENE = 40;
export const DEMO_TRANSITIONS: {name: string; frames: number}[] = [
  {name: 'fade', frames: 12}, {name: 'slide', frames: 12}, {name: 'wipe', frames: 12}, {name: 'clockWipe', frames: 16}, {name: 'flip', frames: 16},
  {name: 'dipToBlack', frames: 14}, {name: 'dipToWhite', frames: 12}, {name: 'flash', frames: 6}, {name: 'whipPan', frames: 10}, {name: 'zoomPunch', frames: 12},
  {name: 'dollyReveal', frames: 18}, {name: 'lightLeak', frames: 20}, {name: 'filmBurnCss', frames: 18}, {name: 'irisOpen', frames: 16}, {name: 'spinZoom', frames: 10},
  {name: 'glitch', frames: 8}, {name: 'pushParallax', frames: 14},
];
export const DEMO_TOTAL = DEMO_FRAMES_PER_SCENE * (DEMO_TRANSITIONS.length + 1) - DEMO_TRANSITIONS.reduce((a, t) => a + t.frames, 0);

const presentationFor = (name: string) => {
  switch (name) {
    case 'fade': return fade();
    case 'slide': return slide({direction: 'from-right'});
    case 'wipe': return wipe({direction: 'from-left'});
    case 'clockWipe': return clockWipe({width: 1080, height: 1920});
    case 'flip': return flip();
    case 'dipToBlack': return dipToBlack();
    case 'dipToWhite': return dipToWhite();
    case 'flash': return flash();
    case 'whipPan': return whipPan({direction: 'left'});
    case 'zoomPunch': return zoomPunch();
    case 'dollyReveal': return dollyReveal();
    case 'lightLeak': return lightLeak();
    case 'filmBurnCss': return filmBurnCss();
    case 'irisOpen': return irisOpen();
    case 'spinZoom': return spinZoom();
    case 'glitch': return glitch();
    default: return pushParallax({direction: 'left'});
  }
};

export const CinematicDemo: React.FC = () => {
  const items: React.ReactNode[] = [];
  items.push(
    <TransitionSeries.Sequence key="s0" durationInFrames={DEMO_FRAMES_PER_SCENE}>
      <Scene label="CẢNH 1" i={0} />
    </TransitionSeries.Sequence>,
  );
  DEMO_TRANSITIONS.forEach((t, k) => {
    items.push(<TransitionSeries.Transition key={`t${k}`} presentation={presentationFor(t.name) as never} timing={T(t.frames)} />);
    items.push(
      <TransitionSeries.Sequence key={`s${k + 1}`} durationInFrames={DEMO_FRAMES_PER_SCENE}>
        <Scene label={`${t.name}\n→ CẢNH ${k + 2}`} i={k + 1} />
      </TransitionSeries.Sequence>,
    );
  });
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <TransitionSeries>{items}</TransitionSeries>
    </AbsoluteFill>
  );
};
