架构概览
========

Penglai-Enclave-sPMP 是一个为 RISC-V 平台实现的可信执行环境（TEE）。本文档提供了面向开发者的系统架构概述，解释了不同组件如何交互以提供安全的隔离执行环境。

Penglai 是一个 **安全** 、 **高性能** 且 **可扩展** 的 TEE 系统，专为 RISC-V 架构设计。它利用 RISC-V 的物理内存保护（PMP）机制，并通过 sPMP（增强型 PMP）扩展，建立了硬件强制的隔离边界，以保护安全隔离区。

**隔离区** 是一个受保护的执行环境，即使在不受信任的系统中运行，且操作系统可能被攻破的情况下，也能提供机密性和完整性保证。

系统架构
--------

Penglai-Enclave-sPMP 采用分层架构，包含以下关键组件：

.. mermaid::

   graph TB
       subgraph 用户空间
           A[用户应用程序]
           B[可信隔离区应用程序]
       end

       subgraph 内核空间
           C[Penglai 隔离区驱动]
       end

       subgraph 固件层
           D[安全监控器]
           E[OpenSBI 固件]
       end

       subgraph 硬件层
           F[RISC-V 处理器]
           G[PMP/SPMP]
       end

       A --> C
       B --> C
       C --> D
       D --> E
       E --> F
       D --> G

关键组件
^^^^^^^^

1. **安全监控器（SM）**

   - 运行在 M 模式（机器模式 - 最特权模式）
   - 管理隔离区生命周期：创建、执行和销毁
   - 控制 PMP/sPMP 配置以强制内存隔离
   - 处理隔离区切换和中断
   - 提供验证服务

2. **OpenSBI 集成**

   - OpenSBI 扩展以包含安全监控器功能
   - 支持 多个 OpenSBI 版本（0.9, 1.0, 1.2, 1.3）
   - 提供与硬件交互所需的固件层

3. **Penglai 隔离区驱动**

   - Linux 内核模块，用于将用户应用程序与安全监控器接口
   - 管理主机 OS 中的隔离区内存分配
   - 提供 IOCTL 接口用于隔离区操作
   - 处理正常世界与安全世界之间的切换

4. **用户空间 SDK**

   - 提供创建和与隔离区交互的 API
   - 允许开发者构建可信应用程序

内存隔离架构
------------

Penglai 利用 RISC-V PMP（物理内存保护）机制，并通过 sPMP 功能扩展，强制实现强隔离。

PMP 和 sPMP
^^^^^^^^^^^

PMP 是 RISC-V 的标准特性，允许机器模式（M 模式）设置物理内存区域的权限。sPMP 扩展增强了以下功能：

- 为安全监控器本身提供额外保护
- 更高效的 PMP 条目管理
- 更好地支持多核系统

内存布局
^^^^^^^^

隔离区具有以下内存区域：

.. mermaid::

   flowchart LR
    subgraph s1["共享内存"]
           A["不受信任的内存缓冲区"]
           B["内核共享缓冲区"]
     end
    subgraph s2["隔离区内存布局"]
           C["隔离区代码（读+执行）"]
           D["隔离区数据（读+写）"]
           E["隔离区堆栈（读+写）"]
           F["空闲内存"]
     end

每个隔离区具有：

- **受保护内存区域** ：仅供隔离区使用，其他软件无法访问
- **不受信任内存** ：用于与主机通信的共享缓冲区
- **内核缓冲区** ：用于与内核通信

隔离区生命周期
--------------

隔离区创建
^^^^^^^^^^

.. mermaid::

   sequenceDiagram
       participant 应用程序
       participant Penglai驱动
       participant 安全监控器
       participant 硬件（PMP）

       应用程序->>Penglai驱动: IOCTL_CREATE_ENCLAVE
       loop 分配隔离区内存
           Penglai驱动->>Penglai驱动: 分配隔离区内存
       end
       loop 加载隔离区代码/数据
           Penglai驱动->>Penglai驱动: 加载隔离区代码/数据
       end
       Penglai驱动->>安全监控器: SBI_SM_CREATE_ENCLAVE
       安全监控器->>安全监控器: 验证隔离区参数
       安全监控器->>安全监控器: 设置隔离区页表
       安全监控器->>硬件（PMP）: 配置 PMP 条目
       安全监控器->>Penglai驱动: 返回隔离区 ID
       Penglai驱动->>应用程序: 返回隔离区句柄

创建过程包括：

1. 应用程序通过 IOCTL 请求创建隔离区
2. 驱动分配内存并加载 ELF 二进制文件
3. 安全监控器使用 PMP 条目配置保护
4. 隔离区初始化并准备运行

参考：`penglai-enclave-ioctl.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave-ioctl.c>`_

隔离区执行
^^^^^^^^^^

.. mermaid::

   sequenceDiagram
       participant 应用程序
       participant Penglai驱动
       participant 安全监控器
       participant 隔离区

       应用程序->>Penglai驱动: IOCTL_RUN_ENCLAVE
       Penglai驱动->>安全监控器: SBI_SM_RUN_ENCLAVE
       安全监控器->>安全监控器: 保存主机上下文
       安全监控器->>安全监控器: 为隔离区配置 PMP
       安全监控器->>隔离区: 跳转到入口点
       隔离区->>安全监控器: OCALL（系统调用）
       安全监控器->>安全监控器: 保存隔离区上下文
       安全监控器->>安全监控器: 为主机重新配置 PMP
       安全监控器->>Penglai驱动: 带回 OCALL 信息
       Penglai驱动->>应用程序: 处理 OCALL 请求
       应用程序->>Penglai驱动: IOCTL_RESUME_ENCLAVE
       Penglai驱动->>安全监控器: SBI_SM_RESUME_ENCLAVE
       安全监控器->>隔离区: 恢复执行

执行流程包括：

1. 应用程序请求执行隔离区
2. 安全监控器保存主机上下文并设置隔离区环境
3. 隔离区执行直到完成或进行 OCALL
4. 对于 OCALL，控制权返回主机以处理请求
5. 应用程序可以在 OCALL 处理后恢复隔离区执行

隔离区销毁
^^^^^^^^^^

当不再需要时，隔离区被销毁：

1. 应用程序请求销毁隔离区
2. 驱动将请求转发给安全监控器
3. 安全监控器清除 PMP 条目
4. 内存被回收

参考：[penglai-enclave.h]

与 OpenSBI 集成
---------------

仓库包含多个 OpenSBI 版本（0.9, 1.0, 1.2, 1.3），并带有 Penglai 修改。安全监控器集成到 OpenSBI 中，并添加了：

1. **SBI 扩展** ：用于隔离区操作的自定义 SBI 调用
2. **隔离区管理** ：管理隔离区生命周期的代码
3. **内存管理** ：增强的 PMP 配置
4. **上下文切换** ：在主机和隔离区之间进行安全切换

SBI 调用用作内核驱动和安全监控器之间的接口：

- ``SBI_SM_CREATE_ENCLAVE`` ：创建新的隔离区
- ``SBI_SM_DESTROY_ENCLAVE`` ：销毁现有隔离区
- ``SBI_SM_RUN_ENCLAVE`` ：执行隔离区
- ``SBI_SM_STOP_ENCLAVE`` ：停止隔离区的执行
- ``SBI_SM_RESUME_ENCLAVE`` ：恢复已停止的隔离区

与 Linux 内核集成
-----------------

Penglai 通过 Penglai 隔离区驱动模块（ ``penglai-enclave-driver`` ）与 Linux 集成。该模块：

1. 提供 设备接口（ ``/dev/penglai_enclave_dev`` ）
2. 实现 IOCTL 命令用于隔离区操作
3. 管理隔离区的内存分配
4. 通过 SBI 调用与安全监控器接口

驱动作为内核模块加载，并提供：

- 隔离区的内存管理
- ELF 加载功能
- IOCTL 接口供应用程序使用
- 共享内存管理

参考：[penglai-enclave-driver.c]

与 openEuler 集成
-----------------

仓库提供了特定支持，以便在 openEuler 发行版中运行 Penglai：

- openEuler 内核的定制构建脚本
- 为 openEuler 兼容性打补丁的 OpenSBI
- 支持 不同版本的 openEuler（v23 之前和之后）
- 针对 openEuler 的 QEMU 启动脚本

这种集成使 Penglai 能够作为 TEE 解决方案在 openEuler 生态系统中使用。

构建和部署选项
--------------

Penglai-Enclave-sPMP 支持多种部署选项：

1. **QEMU** ：使用 QEMU 在模拟环境中运行 RISC-V
2. **物理硬件** ：支持具有适当 PMP 支持的实际 RISC-V 硬件
3. **与 openEuler 集成** ：对 openEuler 发行版的专用支持

构建过程包括：

- 使用 Docker 容器提供一致的构建环境
- OpenSBI、内核模块和 SDK 的独立构建过程
- 基于脚本的构建流程，简化过程

结论
----

Penglai-Enclave-sPMP 通过使用 PMP 和 sPMP 扩展，为 RISC-V 平台提供了一个全面的 TEE 解决方案。其分层架构包括安全监控器、OpenSBI 集成、内核驱动和用户 SDK，创建了一个完整的安全执行环境，适用于可信应用程序。

这种架构在 RISC-V 上实现了机密计算，同时保持了高性能和可扩展性，使其适用于物联网、边缘计算和服务器环境中的各种安全关键应用。
