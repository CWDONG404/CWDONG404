# GitHub 个人主页回档说明

这个仓库使用普通 Git 提交和标签保留每次主页版本，不需要覆盖历史，也不需要强制推送。

## 「一介凡人」的更新与回档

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
