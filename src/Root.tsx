import React from 'react';
import {Composition} from 'remotion';
import {TitleCard, titleCardDefaults} from './compositions/TitleCard/Main';
import {SceneDeck, deckDefaults, deckFrames} from './compositions/SceneDeck/Main';
import {CinematicDemo, DEMO_TOTAL} from './compositions/CinematicDemo/Main';

export const Root: React.FC = () => (
  <>
    <Composition id="CinematicDemo" component={CinematicDemo} width={1080} height={1920} fps={30} durationInFrames={DEMO_TOTAL} />
    <Composition id="TitleCard" component={TitleCard} width={1080} height={1920} fps={30} durationInFrames={90} defaultProps={titleCardDefaults} />
    <Composition id="SceneDeck" component={SceneDeck as any} width={1080} height={1920} fps={30} durationInFrames={deckFrames(deckDefaults.scenes)} defaultProps={deckDefaults as any}
      calculateMetadata={({props}: any) => ({durationInFrames: deckFrames(props.scenes), width: props.w, height: props.h})} />
  </>
);
