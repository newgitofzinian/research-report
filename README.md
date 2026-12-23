# research-report v1.1

面向科研复盘、导师交流和实验组会的中文 Codex 技能。围绕研究者的设计与真实证据，把实验现象整理成可以讨论和验证的问题。

## 安装

将仓库克隆到个人技能目录，再开启新会话。已有同名技能时先保留本地改动。

```sh
git clone https://github.com/newgitofzinian/research-report.git ~/.codex/skills/research-report
```

也可以将完整目录放进项目，在会话中指定 [SKILL.md](SKILL.md)。归档脚本使用 Python 3.10 以上版本及标准库。生成演示文稿需要所在环境支持制稿工具，视觉素材由使用者提供。

## 示例

> 使用 $research-report 复盘本轮实验，区分预期、实际发生的行为和还不能解释的地方。先讲第一节，暂不改文件。

> 使用 $research-report 按已确认的修改意见更新导师汇报，保留我改过的封面。用真实记录解释一次失败，并把我的改进设想标为待验证。

## v1.1 的变化

- 用研究者的设计选择串联参考工作、实现、结果和后续验证。
- 关联已有灵感，分开标注原始证据、可能解释和候选比较。
- 区分模型提议、程序处置和实际执行，核对工具结果是否真正送达。
- 保留逐页讨论与手动修改，为每页写明讲述目标，交付前核对成稿与原件。

详见[复盘模板](references/report-template.md)、[组会改稿指南](references/meeting-slides.md)和[本地归档说明](references/project-adaptation.md)。本仓库不包含研究数据和演示模板。
