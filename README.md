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

[项目规格](PROJECT_SPEC.md)
