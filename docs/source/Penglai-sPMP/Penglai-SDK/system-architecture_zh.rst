系统架构
========

蓬莱SDK为在RISC-V平台上使用蓬莱可信执行环境（TEE）开发可信应用提供了一个全面的框架。本文档探讨了蓬莱SDK的架构设计，解释了各个组件如何协同工作以创建安全飞地。

架构概览
--------

蓬莱利用RISC-V平台上的硬件隔离机制（sPMP和PMP）来创建称为飞地的安全执行环境。系统架构设计在不受信任的主机环境和受信任的飞地环境之间有明确的分隔。

.. mermaid::

    graph TD
        subgraph 主机环境
            A[主机应用]
            B[主机库]
            C[蓬莱飞地驱动]
        end

        subgraph 开发工具
            D[签名工具]
        end

        subgraph 飞地环境
            E[飞地应用]
            F[飞地库]
            G[Musl C库]
            H[加密库]
        end

        A --> B
        B --> C
        C --> E
        D --> E
        E --> F
        E --> G
        E --> H

这种架构在不受信任的主机系统和受信任的飞地代码之间提供了 **强隔离** ，并定义了明确的接口以实现它们之间的安全通信。

核心组件
--------

蓬莱SDK由多个关键组件组成，每个组件在安全计算框架中都有特定的用途：

主机端组件
^^^^^^^^^^

1. **主机库（** ``lib/host`` **）**：为主机应用提供API，以管理飞地的生命周期：

   - 创建和初始化飞地
   - 运行和停止飞地
   - 管理与飞地的通信
   - 支持验证
参考：`penglai-enclave.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h>`_

2. **主机应用**：在正常世界中运行的不可信代码，使用主机库API与飞地交互。

参考：`penglai-enclave.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h>`_

飞地端组件
^^^^^^^^^^

1. **飞地库（** ``lib/app`` **）**：核心库，提供：

   - 飞地入口点定义
   - 飞地内的内存管理
   - OCalls（从飞地到主机的调用）
   - 打印和其他实用功能

2. **加密库（** ``lib/gm`` **）**：实现安全加密操作，包括：

   - SM2椭圆曲线加密
   - SM3哈希算法
   - SM4加密
   - 安全随机数生成
参考：`eapp.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h>`_, [ocall.h](https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/ocall.h)

3. **Musl C库**：专为在飞地内使用而适配的轻量级C标准库实现，提供安全环境中的标准C函数。

参考：`eapp.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h>`_, `ocall.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/ocall.h>`_

开发工具
^^^^^^^^

1. **签名工具**：用于签名飞地二进制文件，建立信任链并确保飞地代码的完整性。
2. **SSL支持**：与加密库集成，用于安全通信。

参考：`penglai_sign_tool.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai_sign_tool.md>`_

内存架构
--------

蓬莱为飞地实现了结构化的内存布局，以确保安全执行：

.. mermaid::

    graph TD
        subgraph 飞地内存布局
            A[代码与数据<br>起始地址0x1000]
            B[堆<br>起始地址brk]
            C[不可信内存<br>地址0x100000000]
        end

        A --> B
        B --> C

内存架构特点：

1. **隔离的飞地内存**：代码、数据和堆区域通过硬件隔离机制（PMP）保护，防止不可信代码访问。
2. **不可信内存区域**：特定内存区域，用于主机和飞地之间的数据共享，具有明确的访问控制。
3. **内存保护**：使用RISC-V物理内存保护（PMP）机制，强制主机和飞地之间的内存隔离。

参考：`eapp.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h>`_

通信接口
--------

主机和飞地环境之间的通信遵循严格定义的路径，以保持安全的同时实现必要的交互：

主机到飞地通信
^^^^^^^^^^^^^^

主机应用通过以下接口与飞地交互：

.. mermaid::

    sequenceDiagram
        participant 主机应用
        participant 蓬莱驱动
        participant 飞地应用

        主机应用->>蓬莱驱动: PLenclave_create()
        蓬莱驱动->>飞地应用: 加载和初始化
        主机应用->>蓬莱驱动: PLenclave_run()
        蓬莱驱动->>飞地应用: 执行飞地代码
        飞地应用-->>蓬莱驱动: 返回/OCALL请求
        蓬莱驱动-->>主机应用: 处理返回/回调

关键主机端函数包括：

- ``PLenclave_init``：初始化飞地结构
- ``PLenclave_create``：创建新的飞地实例
- ``PLenclave_run``：执行飞地代码
- ``PLenclave_stop``：暂停飞地执行
- ``PLenclave_resume``：恢复停止的飞地
- ``PLenclave_destroy``：终止并清理飞地
- ``PLenclave_attest``：生成供远程验证的验证报告

参考：`penglai-enclave.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h>`_

飞地到主机通信（OCALLs）
^^^^^^^^^^^^^^^^^^^^^^^^

飞地可以通过OCALL机制对外部世界进行受控调用：

.. list-table::
   :widths: 30 10 40
   :header-rows: 1

   * - OCALL类型
     - ID
     - 目的
   * - OCALL_NR_WRITE
     - 64
     - 从飞地输出/日志
   * - OCALL_MEMORY_EXTEND
     - 2001
     - 请求额外内存
   * - OCALL_MEMORY_FREE
     - 2002
     - 释放内存
   * - OCALL_SYSCALL
     - 2003
     - 进行系统调用（受限）
   * - OCALL_CACHE_BINDING
     - 2004
     - 缓存管理
   * - OCALL_CACHE_UNBINDING
     - 2005
     - 缓存管理
   * - OCALL_DERIVE_SEAL_KEY
     - 10
     - 获取数据封存密钥

这些OCALL提供了必要的功能，同时维护了信任与不信任代码之间的安全边界。

参考：`ocall.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/ocall.h>`_

参数传递
--------

主机和飞地之间通过明确定义的结构传递参数：

1. **用户参数**：``penglai_enclave_user_param`` 结构包含飞地ID、ELF二进制指针和大小、堆栈大小、不可信内存指针和大小、OCALL缓冲区大小和恢复类型等字段。
2. **验证参数**：``penglai_enclave_attest_param`` 结构包含飞地ID、随机数和验证报告结构。
3. **飞地参数**：``enclave_args`` 结构包含堆栈大小和飞地创建的不可信内存详情。

参考：`param.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/param.h>`_

飞地生命周期
------------

蓬莱中的飞地在其存在期间会经历几个阶段：

.. mermaid::

    graph TD
        Start((开始)) -->|PLenclave_init| Init[初始化]
        Init -->|PLenclave_create| Create[创建]
        Create -->|PLenclave_run| Run[运行]
        Run -->|PLenclave_stop| Stop[停止]
        Stop -->|PLenclave_resume| Run
        Run -->|PLenclave_destroy| Terminate[终止]
        Stop -->|PLenclave_destroy| Terminate
        Terminate --> End((结束))

1. **初始化**：主机分配并初始化飞地结构。
2. **创建**：加载飞地二进制文件，分配并保护内存。
3. **运行**：飞地代码在安全环境中执行。
4. **停止**：飞地执行暂时暂停。
5. **终止**：释放飞地资源并移除保护。

参考：`penglai-enclave.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h>`_

安全特性
--------

蓬莱架构融入了多项安全特性：

1. **硬件隔离**：使用RISC-V PMP（物理内存保护）强制主机和飞地之间的内存隔离。
2. **验证**：远程验证机制允许第三方验证飞地的身份和完整性。
3. **加密服务**：在飞地内提供加密原语以进行安全操作。
4. **飞地签名**：在加载前验证飞地二进制文件的完整性和真实性。

开发流程
--------

开发蓬莱应用涉及以下流程：

1. **编写飞地代码**：使用飞地API创建飞地应用（必须包含带有 ``EAPP_ENTRY`` 和 ``EAPP_RETURN`` 的正确入口点）。
2. **编写主机应用**：创建使用主机API管理飞地生命周期的主机代码。
3. **编译**：使用提供的Makefile模板构建两个组件。
4. **签名飞地**：使用签名工具准备飞地二进制文件以供安全加载。
5. **部署和运行**：主机应用加载并与签名飞地交互。

结论
----

蓬莱SDK架构为在RISC-V平台上开发安全飞地应用提供了一个全面的框架。通过明确分隔信任和不信任代码，并定义它们之间的明确接口，它使开发者能够创建具有强安全保证的应用。

该系统利用基于硬件的隔离机制，同时为飞地和主机开发提供灵活的API。这种架构支持广泛的安全计算用例，从加密操作到可信数据处理。
