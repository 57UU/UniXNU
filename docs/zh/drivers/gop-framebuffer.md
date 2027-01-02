# GopFramebuffer

::: warning LLM-Docs 进度与 PR 同步要求
修改 `GopFramebuffer` 或提交显示与直扫相关 PR 前，先查阅 [UniXNU/LLM-Docs](https://github.com/UniXNU/LLM-Docs) 中的当前进度、启动参数、直扫不变量和已知边界。提交 GPU 或显示栈相关 PR 时必须按 [CONTRIBUTING.md](https://github.com/UniXNU/LLM-Docs/blob/main/CONTRIBUTING.md) 同步更新 `UniXNU/LLM-Docs` 并在两个 PR 中互链。
:::

先按[适配流程](/zh/porting/display)准备板级输入、修改源码、接入构建并逐步验证。

使用固件 GOP 交接的 framebuffer 呈现。

[源码仓库](https://github.com/UniXNU/GopFramebuffer).

实现通过 PE_current_console 读取固件 framebuffer，并集成所选 MobileFramebuffer ABI。板级接口提供显示策略和 GPU scanout 集成。

Sirius 的板级实现保留 1080 × 2240 的固件 GOP。在 iPadOS 17.7.11 上，显示队列等待生产者完成对 IOSurface 的写入，通过 Adreno 616 的 A2D 将 1170 × 2532 的手机画布缩放到面板，复制完成后才释放读权限。对照 `NEMMC fb copies` 和 `NEMMC GPU frames` 可检查送屏，`GPU render` 记录 Metal 渲染。合成器时钟由定时器提供。

Sirius 在 22H390 上通过 DSI0 控制 OLED 亮度，接收 IOMFB 和 USB 请求。帧缓冲省略 `backlight-control`，因为该属性会触发 libEDR 通知，而 CoreBrightness 需要匹配 `AppleARMBacklight` 服务才能启动接收端。

直接显示路径在首次成功查询 GPU fence 时固定该次交换的等待目标。锁忙或查询不可用时，间隔 200 微秒重试。等待达到 250 毫秒时记录慢帧并继续等待。目标完成或交换取消前，屏幕保留上一帧；取消交换会清理重试定时器和等待目标。

## 集成

组件目录记录实现范围、硬件与 OS 要求、板级依赖、源码版本、构建阶段、输出和运行时标识符。所选配置按依赖顺序运行构建命令。

```sh
./unixnu build kernel -D /path/to/device
```

[组件目录](/zh/reference/components)

帧诊断保留分配、命令、完成处理及 GPU、显示时间线，像素抓取关闭。使用方法见 [GPU 帧诊断](/zh/porting/gpu-diagnostics)。

帧诊断从已准备好的直接显示槽位读取物理地址。验证阶段尚未映射时记录零地址，提交切换时补充映射地址。诊断观察代码不准备描述符，也不查询其物理段。
