import {Config} from '@remotion/cli/config';

// Cổng cố định để .claude/launch.json luôn mở đúng địa chỉ http://localhost:3123
Config.setStudioPort(3123);
Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
Config.setCodec('h264');
// public/raw -> ../Raw, public/broll -> ../Broll (symlink) để staticFile('raw/ten.mp4') chạy được.
