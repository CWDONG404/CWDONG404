# GitHub 个人主页回档说明

这个仓库使用普通 Git 提交和标签保留每次主页版本，不需要覆盖历史，也不需要强制推送。

## 「凡人修仙 · 松间剑鹤」的更新与回档

主页沿用最初的山谷、题字和灵草园。每格一天，每列从周日开始，手机分两畦。青芽、碧叶、金花和朱花依次对应 GitHub 的四档贡献等级。每次生成都读取 GitHub 提供的日历汇总，无需保存仓库名称。

约第 5 秒，腰间小瓶凝成的露珠落入池中。水纹和花期依据同一个波心、距离和速度计算。约第 9 秒，最近一株灵草旁的金萤飞上松梢，画面显示这一天的日期和次数。七十二柄飞剑对应最近七十二个日历日，有贡献的日子带金穗，剑光化鹤时相应的羽尖也呈金色。主场景每 52 秒循环，凝露每 26 秒一次。系统偏好减少动态效果时，主页选用独立静帧。

运行 `python -B -m unittest discover -s scripts -p test_valley.py -v` 可离线检查。每日任务只更新 `assets/valley/*.svg`，可在 Actions 中手动运行 `Update contribution animation`。

要回到没有剑鹤的山谷原版，确认工作区干净后执行下面的命令。若想恢复茶盏版，将第一行的提交号换成 `9e6c390cb813fed8af17b4359e9aecf0da654468` 即可。

~~~powershell
$source = '9a9e8819c403233b322d98def6596875541bb69b'
git switch main
git pull --ff-only
git restore --source=$source -- README.md ROLLBACK.md .github/workflows/contribution-animation.yml scripts/valley.py scripts/test_valley.py assets/valley
git add README.md ROLLBACK.md .github/workflows/contribution-animation.yml scripts/valley.py scripts/test_valley.py assets/valley
git commit -m "恢复此前的个人主页和贡献日历"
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
