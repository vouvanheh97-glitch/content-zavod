import React from 'react';
import {Composition} from 'remotion';
import {Nadpis, type Props} from './Nadpis';

// Длину и частоту кадров передаёт скрипты/nadpis.py, тут значения для студии.
const primer: Props = {
	fps: 30,
	frames: 90,
	size: 56,
	y: 275,
	fon: false,
	text: [[0, 60, 'Первая строка|вторая строка']],
};

export const Root: React.FC = () => (
	<Composition
		id="Nadpis"
		component={Nadpis}
		width={1080}
		height={1920}
		fps={30}
		durationInFrames={90}
		defaultProps={primer}
		calculateMetadata={({props}) => ({
			fps: props.fps,
			durationInFrames: props.frames,
		})}
	/>
);
