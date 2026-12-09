# Mass Crossing

从两个离散分布的坐标与质量构建运输问题，求有收敛证据的熵正则耦合，对已收敛计划执行属性转移与重心映射。

面向分布对齐和小规模表征分析。将正质量支持交给对数域 Sinkhorn 标定，返回完整坐标上的稠密耦合、边际残差、原运输代价和带熵正则的目标。输入质量各自归一到 1，可使用平方欧氏距离或显式非负代价矩阵。

## Python API

```python
from masscrossing import Cloud, SolverConfig, from_clouds, project, solve

source = Cloud(((0,), (2,)), (1, 1))
target = Cloud(((0,), (1,)), (1, 1))
plan = solve(from_clouds(source, target), SolverConfig(0.8))
print(plan.progress, project(plan, (10, 30)))
```

## 跨域调配 API

来源批次携带整批权重与来时标签，经单向下游通道到达只接收允许标签的目标。通道容量被所有标签共用，处理费与容量占用按进入权重计算；登记了留存比例的通道留存对应份额，其余权重转发，通道还可指定下一站标签。`dispatch` 返回处理费最低的计划，条件无法同时满足时抛出 `DeliveryInfeasible`。

```python
from masscrossing import Channel, DeliveryNetwork, Source, Target, dispatch

network = DeliveryNetwork(
    sources=(Source('entry', 'X', 10), Source('entry', 'Y', 6)),
    channels=(
        Channel('c1', 'entry', 'hub', 14, 5),
        Channel('c2', 'entry', 'hub', 8, 3, retention=0.25),
        Channel('c3', 'hub', 'trainA', 12, 0, relabel=(('Y', 'X'),)),
        Channel('c5', 'hub', 'trainB', 4, 0),
    ),
    targets=(Target('trainA', 12, ('X',)), Target('trainB', 2, ('Y',))),
)
plan = dispatch(network)
print(plan.total_fee)                       # 最低处理费
print(plan.usage('c2').used_capacity)       # 调配人员查询通道用量
print(plan.delivery('trainA').by_label)     # 训练方按到站标签查询交付权重
```

原有来源到目标的直接配对继续可用：不提供通道、让来源与目标位于同一站点即可。

## Linux 运行方式

需要 Python 3.11.2，依赖均来自标准库。从仓库根目录运行以下命令，编译源码并运行全部示例。

```sh
python3 -m compileall -q masscrossing examples
python3 -B -m examples
```

也可使用 Docker。构建阶段核对 Python 版本并编译包，默认命令运行全部示例。

```sh
docker build -t masscrossing .
docker run --rm --network none masscrossing
```

| 场景 | 独立运行 | 预期结果 |
| --- | --- | --- |
| 对称耦合 | `python3 -B -m examples balanced` | 对称计划保留两个边际 |
| 零质量坐标 | `python3 -B -m examples zero` | 零质量点保持空且不会转移属性 |
| 低温大尺度 | `python3 -B -m examples scale` | 低温高成本时仍返回可用耦合 |
| 转置复验 | `python3 -B -m examples asymmetric` | 反向计划在容差内转置一致 |
| 边际容差 | `python3 -B -m examples strict` | 严格容差走更多迭代 |
| 预算耗尽 | `python3 -B -m examples bounded` | 属性转移拒绝诊断用计划 |
| 属性转移 | `python3 -B -m examples transfer` | 总属性质量在边际误差内守恒 |
| 重心投影 | `python3 -B -m examples barycentric` | 结果遵循目标质量配比 |
| 温度与边脱落 | `python3 -B -m examples sweep` | 展示温度和弱匹配边的质量 |
| 分布比较 | `python3 -B -m examples divergence` | 相同分布的去偏结果为零 |
| 跨域调配 | `python3 -B -m examples routing` | 最低处理费计划含通道用量与按标签交付 |
| 无法交付 | `python3 -B -m examples undeliverable` | 条件冲突时说明无法交付 |

[项目规格](PROJECT_SPEC.md)
