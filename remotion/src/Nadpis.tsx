import {loadFont} from '@remotion/fonts';
import {Video} from '@remotion/media';
import React from 'react';
import {
	AbsoluteFill,
	interpolate,
	staticFile,
	useCurrentFrame,
	useVideoConfig,
} from 'remotion';

// [с, по, "строка|строка", y, x середины, размер], как в json надписи
export type Stroka = [number, number, string, number?, number?, number?];
// Слово, которое герой берёт пальцами и выкидывает. x правый край, y верх строки, put: [кадр, сдвиг x, сдвиг y]
export type Brosok = {t: string; x: number; y: number; put: [number, number, number][]};
export type Props = {
	fps: number;
	frames: number;
	size: number;
	y: number;
	fon: boolean; // true: ролик виден под буквами (студия), false: только буквы на прозрачном
	font?: 'obychnyi' | 'kino'; // obychnyi: Geologica, kino: Prata, титры как в кино
	ten?: number; // сила тени, 1 обычная, больше для светлого фона
	text: Stroka[];
	sleva?: number; // левый край строк в точках, без него строки по центру
	brosok?: Brosok;
};

loadFont({
	family: 'Geologica',
	url: staticFile('Geologica.ttf'),
	weight: '100 900',
});
loadFont({family: 'Prata', url: staticFile('Prata.ttf')});

const Bukvy: React.FC<{t: string; ten?: number; kray?: 'left' | 'center' | 'right'}> = ({t, ten, kray = 'center'}) => (
	<div
		style={{
			position: 'absolute',
			inset: 0,
			textAlign: kray,
			whiteSpace: 'nowrap',
			color: ten ? 'rgba(0,0,0,0.78)' : 'white',
			WebkitTextStroke: ten ? `${6 * ten}px rgba(0,0,0,0.78)` : undefined,
			filter: ten ? `blur(${3 * ten}px)` : undefined,
		}}
	>
		{t}
	</div>
);

export const Nadpis: React.FC<Props> = ({size, y, text, fon, font = 'obychnyi', ten = 1, sleva, brosok}) => {
	const frame = useCurrentFrame();
	const {fps, width} = useVideoConfig();
	const s = frame / fps;
	const kino = font === 'kino';
	const stil = (razmer: number): React.CSSProperties => ({
		position: 'absolute',
		width,
		height: razmer * 1.25,
		lineHeight: `${razmer * 1.25}px`,
		fontFamily: kino ? 'Prata' : 'Geologica',
		fontSize: razmer,
		fontWeight: kino ? 400 : 600,
		letterSpacing: kino ? '0.04em' : undefined,
		fontVariationSettings: kino ? undefined : "'CRSV' 0, 'SHRP' 0, 'slnt' 0",
	});
	const kray = sleva === undefined ? 'center' : 'left';
	const put = brosok?.put ?? [];
	const sdvig = (k: 1 | 2) =>
		interpolate(frame, put.map((q) => q[0]), put.map((q) => q[k]), {
			extrapolateLeft: 'clamp',
			extrapolateRight: 'clamp',
		});

	return (
		<AbsoluteFill>
			{fon ? (
				<Video
					muted
					src={staticFile('video.mp4')}
					style={{width: '100%', height: '100%', objectFit: 'fill'}}
				/>
			) : null}
			{/* Надпись появляется резко и убирается резко, без плавности */}
			{text.map(([a, b, t, yy, xx, rr], i) => {
				if (s < a || s >= b) return null;
				const razmer = rr ?? size;
				return t.split('|').map((q, n) => (
					<div
						key={`${i}-${n}`}
						style={{
							...stil(razmer),
							left: sleva ?? (xx ?? width / 2) - width / 2,
							top: (yy ?? y) + n * razmer * 1.25,
						}}
					>
						<Bukvy ten={ten} t={q} kray={kray} />
						<Bukvy t={q} kray={kray} />
					</div>
				));
			})}
			{brosok ? (
				<div style={{...stil(size), left: brosok.x - width + sdvig(1), top: brosok.y + sdvig(2)}}>
					<Bukvy ten={ten} t={brosok.t} kray="right" />
					<Bukvy t={brosok.t} kray="right" />
				</div>
			) : null}
		</AbsoluteFill>
	);
};
