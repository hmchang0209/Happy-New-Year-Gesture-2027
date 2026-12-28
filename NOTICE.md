# 第三方素材说明

本模板配套「虾米哥搞 AI」豆包工作互动贺卡教程。仅提供模板、示意文字和交互音效，不包含示例人物照片或背景歌曲。制作时请使用自己有权发布的照片和文字。

- 手部关键点识别采用 Google MediaPipe Hand Landmarker float16 v1 与 @mediapipe/tasks-vision 0.10.22-rc.20250304。Copyright Google LLC，Apache License 2.0。许可证见 Apache-2.0.txt。JS/WASM 与模型文件采用本地打包、压缩方式加载，页面增加了自定义 Worker、手势判定与交互逻辑。上游 https://github.com/google-ai-edge/mediapipe ，模型 https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task 。
- 楼宇贴图使用 ambientCG Facade 015，CC0，转为 WebP。https://ambientcg.com/view?id=Facade015
