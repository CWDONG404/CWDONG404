# GitHub 个人主页回档说明

这个仓库使用普通 Git 提交和标签保留每次主页版本，不需要覆盖历史，也不需要强制推送。

## 北京时间四景

所有访客看到同一时段的山谷。电脑和手机各有动画与静帧，浏览器根据 900 像素的宽度分界和「减少动态效果」选择版本。网站和系统的深浅主题不参与选景。

| 北京时间 | 画面 | 文件前缀 |
| --- | --- | --- |
| 05:00 至 08:00 前 | 朝霞与晨雾 | `dawn` |
| 08:00 至 17:00 前 | 晴空与云海 | `day` |
| 17:00 至 19:00 前 | 夕阳与晚霞 | `dusk` |
| 19:00 至次日 05:00 前 | 月色与萤火 | `night` |

[独立画卷](https://valley.cwdong404-valley-preview.workers.dev/)与 GitHub 主页共用四个固定入口。Worker 在取图时用北京时间选景，切换时不修改 README。已打开的 GitHub 标签页需要刷新才能重新请求画面，GitHub 图片代理也可能短暂缓存。独立画卷在页面开着时会自行请求下一时段的图。

| 画幅 | 动画 | 静帧 |
| --- | --- | --- |
| 宽屏 | [valley.svg](https://valley.cwdong404-valley-preview.workers.dev/valley.svg) | [valley-still.svg](https://valley.cwdong404-valley-preview.workers.dev/valley-still.svg) |
| 手机 | [valley-mobile.svg](https://valley.cwdong404-valley-preview.workers.dev/valley-mobile.svg) | [valley-mobile-still.svg](https://valley.cwdong404-valley-preview.workers.dev/valley-mobile-still.svg) |

### 每日贡献更新

灵草园按 GitHub 公开贡献日历逐格绘制。每格保留对应日期的次数和等级，贡献总数为所有格子的次数之和，活跃日为有贡献的格子数。若 GitHub 的汇总数字与逐日合计不同，Actions 会记录两者和日期范围，继续按逐日数据发布。日历长度异常、日期缺失或重复、次数与等级不符时仍会停止发布。

[Update contribution calendar](https://github.com/CWDONG404/CWDONG404/actions/workflows/contribution-animation.yml) 由 GitHub Actions 执行。计划从北京时间 08:17 起每 3 小时检查一次。GitHub 调度可能延迟。到期后首个成功的任务用当次运行的临时令牌查询公开贡献汇总。生成并验证 16 张 SVG 后，机器人把图片和 `assets/valley/snapshot.json` 一起提交，之后的定时检查跳过重复发布。手动运行及推送生成器、原画、工作流或 Worker 代码也会刷新。查询或校验失败时保留上次成功提交，下一次定时检查可接手。

Worker 只读公开的清单和对应图片。清单在边缘短时缓存，新图需要通过 SHA-256 校验。上游暂时不可用时，优先返回同场景、同画幅、同动效的已验证缓存，再退到部署时的整套画卷。[时钟接口](https://valley.cwdong404-valley-preview.workers.dev/clock.json)显示清单时间，各图片的 `X-Valley-Snapshot` 是实际返回的日历时间。响应头 `X-Valley-Source` 的 `github`、`cache`、`bundle` 分别表示新取的图片、已验证缓存和随包画卷。

### 复验与恢复

- 在仓库根目录执行 `python -B -m unittest discover -s scripts -p test_valley.py -v` 与 `node --test worker/test/*.test.mjs`。使用 Python 3.11+ 和 Node.js 24。
- 在 `worker` 目录执行 `npm ci --ignore-scripts`、`npm run build`，只做打包检查。执行 `npm run probe -- https://valley.cwdong404-valley-preview.workers.dev/` 验证已部署的图片内容和缓存响应。安装 Chrome 后还可执行 `npm run rollover` 模拟跨时段，以及 `npm run visual -- https://valley.cwdong404-valley-preview.workers.dev/` 验证在线画面。
- 每日更新无需部署。修改 Worker 代码后需使用有对应权限的 Cloudflare 账号在 `worker` 目录执行 `npm run deploy`。GitHub 仓库和工作流都不保存 Cloudflare 凭据。
- 如需恢复之前的 Worker 版本，在 Cloudflare 的 Workers & Pages 中选择 `valley`，从部署记录恢复已验证的版本。若图片服务整体不可用，可将 README 中的四个入口改回 `./assets/valley/night` 对应的四张本地画卷，保留每日更新。这样会固定为月夜，直至恢复动态入口。
- 切换前的 Git 版本为 `0a09788b5bed88f2fb8156c4cdb61b0d1cb9a59d`。若需同时恢复旧工作流，先确认它将重新按定时任务改写 README。

## 「丙等天才 · 青竹蜂云剑」的更新与回档

「丙等天才」的笔迹保存在 `assets/valley/art/ink.webp` 的透明通道中。朝霞用松墨色，月夜用暖白色。题字随画卷内嵌，访客无需安装字体。

一格一天，每列从周日开始，手机分两畦。青芽、碧叶、金花和朱花依次对应 GitHub 的四档贡献等级。生成器只读取贡献日历汇总，无需保存仓库名称。

青竹蜂云剑飞出松林，在画外折返，左右交替横扫灵草园。每剑在半秒内横贯一行，剑锋到达另一端的瞬间，整行灵草同时消失。空行跳过，手机先扫完上畦，再扫下畦。最后一剑出画后，小绿瓶滴下一滴灵液，原有的花叶按水波抵达各自格子的顺序复生。每轮的时长由有灵草的行数决定。减少动态效果时，画卷始终显示完整的药园。

像素剑和路线见 `scripts/bamboo.py`，滴露与水波见 `scripts/breeze.py`。运行 `python -B -m unittest discover -s scripts -p test_valley.py -v` 可离线检查。每日任务一并更新画卷和校验清单。

要回到上一版，先确认工作区干净，再执行以下命令。

~~~powershell
$source = '4c1dfd781570a2dac8f9e5b044e0045bfdda33b5'
git switch main
git pull --ff-only
git restore --source=$source --staged --worktree -- README.md ROLLBACK.md .github/workflows/contribution-animation.yml scripts/valley.py scripts/test_valley.py scripts/bamboo.py assets/valley
git commit -m "恢复上一版的山谷与灵草园"
git push origin main
~~~

## 「散修志 · 百日渡」的更新与回档

朱鲤与纸舟演绎 2026 年 3 月 26 日和 7 月 5 日之间的一百日留白。盏沿滚动记录 GitHub 原生贡献日历，按日期排列，每个活跃日一处金纹，四档长短取自当天等级。历史渡口移出日历后，旧桥仍保留，活跃日的灯沿两侧实桥排列。未记录的日期不会点灯。

原有每日任务只读取匿名贡献汇总，使用 Python 标准库生成八张独立 SVG，分别适配昼夜、桌面与手机、动态与静帧。每张图的说明里保存日历时间范围、贡献总数和北京时间。若数据不完整，生成器停止，不覆盖旧图。

恢复上一版的山谷与灵草园可在干净的工作区执行以下命令。旧画面和原画仍在仓库里。

~~~powershell
git switch main
git pull --ff-only
git restore --source=9a9e8819c403233b322d98def6596875541bb69b -- README.md ROLLBACK.md .github/workflows/contribution-animation.yml scripts/valley.py scripts/test_valley.py
git add README.md ROLLBACK.md .github/workflows/contribution-animation.yml scripts/valley.py scripts/test_valley.py
git commit -m "恢复山谷与灵草园"
git push origin main
~~~

## 「凡人修仙」的更新与回档

主页使用一幅画卷。晨昏两幅底图和透明题字保存在 `assets/valley/art`，灵草园由 `scripts/valley.py` 按 GitHub 日历生成。每个有贡献的日期长出一株灵草，颜色与花叶形态表示当天的贡献等级。手机端按周分成两行，减少动态效果时使用静帧。

原有的定时任务只查询贡献日历的每日汇总，生成八种 SVG，保留 README 的正文。每张图的说明中都有北京时间。手动更新可以在 Actions 中运行 `Update contribution animation`。

如需恢复上一版，以下提交已经去掉了旧版开头的示例段落。请先确认工作区干净。

```powershell
git switch main
git pull --ff-only
git restore --source=ba4c2c7959e466d6811731b01e1034c488dae7db -- README.md .github/workflows/contribution-animation.yml scripts/station.py scripts/test_station.py assets/station
git add README.md .github/workflows/contribution-animation.yml scripts/station.py scripts/test_station.py assets/station
git commit -m "revert: restore the previous profile and calendar"
git push origin main
```

## 从 404 号观测站退回钛灰掌机

观测站沿用原工作流的每日计划和手动触发入口。它通过 GitHub Actions 自带的令牌读取贡献日历的每日汇总，在仓库内生成桌面、手机和对应的两张静帧。更新时只提交四张日历图片和 README 的北京时间。首页上的数字是最近一次生成时的快照。

如需恢复掌机，在干净的工作区执行下列命令。旧掌机的素材和脚本仍保留在仓库里。恢复工作流的提交会触发一次原版生成任务。

```powershell
git switch main
git pull --ff-only
git restore --source=a79f27bc96b0d3560d666079a303f26a7755142a -- README.md .github/workflows/contribution-animation.yml
git add README.md .github/workflows/contribution-animation.yml
git commit -m "revert: restore the titanium handheld and its daily workflow"
git push origin main
```

贡献可见性由 GitHub 个人主页的贡献设置控制。更改设置会影响后续快照，已经写进公开 Git 历史的旧图片仍可查看。

## 从黑金版退回此前的白灰版

黑金版合并前的主页保存在标签 `profile-before-black-gold-20260824`。如果以后不喜欢黑金版，可以恢复这几个主页文件并创建一次普通回档提交：

```powershell
git switch main
git pull --ff-only
git restore --source profile-before-black-gold-20260824 -- README.md ROLLBACK.md
git rm .github/workflows/contribution-animation.yml
git rm assets/contribution-snake-dark.svg assets/contribution-snake-light.svg
git commit -m "revert: restore profile before black-gold redesign"
git push origin main
```

这不会删除任何历史。黑金版自身保存在标签 `profile-black-gold-20260824` 和分支 `black-gold-preview` 中，之后仍可恢复。

## 撤销某一次修改

先用 `git log --oneline` 找到需要撤销的提交，再执行：

```powershell
git switch main
git pull --ff-only
git revert <提交哈希>
git push origin main
```

这会创建一个新的撤销提交，并完整保留历史。

## 从基线重新制作

如果想把主页整体恢复到首次改版前，而不改写提交历史：

```powershell
git switch main
git pull --ff-only
git restore --source profile-baseline-20260824 -- README.md
git commit -m "revert: restore profile baseline"
git push origin main
```

## 查看已有版本

```powershell
git log --oneline --decorate
git tag --list "profile-*"
```

> 如果希望完全恢复到“没有个人主页仓库”的状态，还需要在 GitHub 中把仓库设为私有或删除仓库；这属于额外的账号级操作，不会自动执行。
