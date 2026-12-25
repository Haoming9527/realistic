# The 6:18 departure in Three.js

[Walk without the skill](https://haoming9527.github.io/realistic/threejs/without/) · [Walk with Realistic](https://haoming9527.github.io/realistic/threejs/with/)

> Use Three.js to create a walkable 3D scene of a vast 1930s railway station at sunrise. Steam drifts above a locomotive under a glass roof. A brass clock reads 6:18. Two worn suitcases sit on the wet platform between the trains.

Two fresh Codex sessions used GPT-6.3 Astra Low on the same machine with no time limit or reference images. Only the second had Realistic selected. Both returned standalone HTML using Three.js 0.180.0. Their individual browser checks were blocked by the sandbox, so neither saw a live browser preview. The blind comparison happened after both submissions were final.

| View | Without Realistic | With Realistic |
| --- | --- | --- |
| Opening | ![Opening](without-realistic/start.png) | ![Opening](with-realistic/start.png) |
| Forward | ![Approach](without-realistic/approach.png) | ![Approach](with-realistic/approach.png) |
| Turn back | ![Reverse](without-realistic/reverse.png) | ![Reverse](with-realistic/reverse.png) |

## Browser checks

| Median of three runs | Without Realistic | With Realistic |
| --- | ---: | ---: |
| First screen draw | 664 ms | 975 ms |
| Mean animation rate | 60 fps | 60 fps |
| Median frame interval | 16.7 ms | 16.7 ms |
| 95th percentile interval | 16.7 ms | 16.7 ms |

The original module projects ran one at a time in fresh headless Chrome 159 processes on loopback at 1280 × 720, DPR 1, NVIDIA GB10 hardware rendering. Startup measures navigation to the first draw submitted to the screen framebuffer. Frame intervals come from requestAnimationFrame during a four-second W input after warmup. The 60 Hz ceiling limits what these figures say about GPU cost.

For the images, each camera started at its authored position, walked forward for two seconds and turned approximately 180 degrees. Identical inputs cover different distances because the layouts differ. Both cameras stopped at a lateral boundary, and both floor reflection matrices changed during a sidestep. Both standalone HTML files also opened and responded to walking offline. The website adds navigation around each original scene. The benchmark used the submitted versions. One pair cannot establish a general advantage.
