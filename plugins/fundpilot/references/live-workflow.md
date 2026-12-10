# 真实数据与 Controller

本地源码在项目中，已安装插件使用自身 runtime。调用始终显式传工作区绝对路径 W；不要假定插件缓存父目录是项目。

入口 start 接收本次 intake 文件和真实 sealed snapshot，执行：校验输入和源文件 → 按公开战略规则生成候选 → 计算真实指标与行业证据 → 研究 → 独立 Critic → 代码检查 → 待人工验收。

```powershell
python "P/scripts/fundpilot_tools.py" status --run-dir "R"
python "P/scripts/fundpilot_tools.py" pause --run-dir "R"
python "P/scripts/fundpilot_tools.py" resume --run-dir "R"
python "P/scripts/fundpilot_tools.py" cancel --run-dir "R"
```

暂停/取消先写控制请求，在安全检查点生效；不要对正在运行的模型重复派发任务。进程仍存活或输入、代码、提示词发生变化时，恢复要先核对，不能静默重用。

默认最多 3 轮、6 次模型调用、1800 秒，总预算持久化。每次模型调用前扣减调用预算，单次限时 360 秒。终止、取消或耗尽的任务不自动续跑。修改任务需建立新运行并保留旧记录。

状态与交付文件通过 Controller 原子更新；锁防止双 Controller 同时写入。输出被修改后，旧审核和人工接受检查失效。模型调用处于只读 sandbox；这是本地可信工作区原型，不是多租户身份授权服务。

数据按字段和来源保存，行业分类保留同花顺体系。基金净值含运营费用，不再次扣管理费；客户渠道交易费另行核对。公开持仓按披露时点解释，不宣称实时全持仓。未获得的全量穿透持仓、估值或拥挤度不能由模型猜测，也不能授权相应战术配置。
