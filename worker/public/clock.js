// 所有边界均为北京时间。UTC 算术与运行机器、访客的本地时区无关。
export const scenes = [
  { key: 'dawn', name: '朝霞', start: 5, end: 8 },
  { key: 'day', name: '白昼', start: 8, end: 17 },
  { key: 'dusk', name: '黄昏', start: 17, end: 19 },
  { key: 'night', name: '月夜', start: 19, end: 5 }
];

export const variants = ['', '-mobile', '-still', '-mobile-still'];
const HOUR = 3600000;

export function beijing(ms) {
  return new Date(ms + 8 * HOUR);
}

export function sceneAt(ms) {
  const hour = beijing(ms).getUTCHours();
  return scenes.find(s => hour >= s.start && hour < s.end) ?? scenes[3];
}

export function nextBoundary(ms) {
  const hour = beijing(ms).getUTCHours();
  const hours = (sceneAt(ms).end - hour + 24) % 24;
  return Math.floor(ms / HOUR) * HOUR + hours * HOUR;
}

export function imagePath(scene, variant) {
  return (scene === 'auto' ? '/valley' : '/art/' + scene) + variant + '.svg';
}
