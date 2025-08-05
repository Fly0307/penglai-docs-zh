Penglai SDK
===========

Penglai SDK是一个用于在RISC-V架构上使用Penglai可信执行环境（TEE）构建安全应用程序的开发工具包。它为开发者提供了必要的库、工具和示例，以便创建利用基于硬件的隔离来保护敏感数据和操作的应用程序。

Penglai是一个利用物理内存保护（PMP）机制实现的RISC-V TEE，用于创建称为 **飞地** 的隔离执行环境。这些飞地保护敏感代码和数据免受未经授权的访问，即使在操作系统被攻破的情况下也能如此。

Penglai SDK特别针对PMP和sPMP（增强型物理内存保护）版本的Penglai。如果你正在寻找TVM（可信虚拟机）版本，有一个单独的SDK仓库可供使用。

核心组件
--------

Penglai SDK由几个关键组件组成：

.. list-table:: SDK核心组件
   :header-rows: 1
   :widths: 25 75

   * - 组件
     - 描述
   * - **主机库**
     - 用于从非信任环境管理飞地的API
   * - **飞地库**
     - 用于开发安全飞地应用程序的工具和API
   * - **演示应用程序**
     - 展示各种飞地用例的示例代码
   * - **签名工具**
     - 用于对飞地代码进行加密签名的实用程序
   * - **musl libc**
     - 用于飞地内的轻量级C库实现

这些组件共同提供了一个完整的开发环境，用于开发具有硬件支持的安全保证的安全应用程序。

应用模型
--------

使用Penglai SDK构建的应用程序遵循一种分体架构，包含两个主要组件：

.. mermaid::

   graph TD
       subgraph UntrustedEnvironment [非信任环境]
           A[主机应用程序]
       end
       subgraph TrustedEnvironment [信任环境飞地]
           B[飞地应用程序]
       end
       A -->|创建和管理| B
       B -->|返回结果| A

1. **主机应用程序**：在非信任环境中运行，负责：
   
   - 创建和管理飞地的生命周期
   - 向飞地提供输入数据
   - 处理来自飞地的输出

2. **飞地应用程序**：在安全环境中运行，负责：
   
   - 处理敏感数据
   - 执行安全关键操作
   - 保护系统其他部分的秘密

这种分离允许开发者通过仅将安全关键代码放置在飞地内，来最小化可信计算基（TCB）。

关键特性
--------

飞地生命周期管理
~~~~~~~~~~~~~~~~

SDK提供了一个全面的API，用于管理飞地的整个生命周期：

.. mermaid::

   sequenceDiagram
       participant 主机
       participant 飞地
       主机->>主机: PLenclave_init()
       主机->>主机: enclave_param_init()
       主机->>飞地: PLenclave_create()
       主机->>飞地: PLenclave_attest()
       主机->>飞地: PLenclave_run()
       飞地-->>主机: EAPP_RETURN()
       主机->>主机: PLenclave_finalize()

诸如 ``PLenclave_create()``、``PLenclave_run()`` 和 ``PLenclave_destroy()`` 等函数允许主机应用程序创建、执行和终止安全飞地。

验证
~~~~

Penglai提供了 **验证** 机制——验证飞地身份和完整性的过程。这允许远程方验证他们是否在与具有预期代码的真实飞地进行通信。

``PLenclave_attest()`` 函数生成一个加密报告，证明飞地的身份和状态。

内存隔离
~~~~~~~~

Penglai在飞地与系统其余部分之间实施严格的内存隔离：

.. code-block:: text

   /***********************/  
   /*    非信任内存    */
   /***********************/  
   /*        堆         */
   /***********************/  
   /*      代码与数据    */
   /***********************/  

飞地内存布局将代码、数据、堆和非信任内存区域分开，确保敏感信息在飞地内得到保护。

加密服务
~~~~~~~~

SDK包括对各种加密操作的支持，包括：

- 标准加密（AES加密/解密）
- 中国国家加密标准（SM2/SM3/SM4）
- 数据封存以实现安全存储

这些服务使安全通信、数据保护和持久安全存储成为可能。

入门指南
--------

要开始使用Penglai SDK进行开发：

1. 设置适当的RISC-V开发环境
2. 克隆SDK仓库
3. 使用提供的Makefile编译SDK
4. 探索演示应用程序以了解开发模式
5. 按照提供的模板创建自己的飞地应用程序

有关设置和使用SDK的详细步骤，请参阅 :doc:`quick-start_zh` 指南。

用例
----

Penglai SDK适用于各种安全敏感应用程序：

1. **安全密钥管理**：在受保护的环境中存储和处理加密密钥
2. **机密计算**：处理敏感数据而不将其暴露给操作系统
3. **安全认证**：实现受系统妥协保护的认证逻辑
4. **金融应用程序**：在防篡改环境中处理金融交易
5. **IoT安全**：以最小开销增强RISC-V_based IoT设备的安全性

演示目录包含诸如质数计算、AES加密和数据封存等示例，展示了这些功能。

社区和资源
----------

Penglai是一个开源项目，欢迎通过合并请求和拉取请求进行贡献。

文档目录
--------

.. toctree::
   :maxdepth: 2
   :caption: SDK文档

   quick-start_zh
   understanding-enclaves_zh
   development-environment_zh
   running-demo-apps_zh
   system-architecture_zh
   security-model_zh
   memory-isolation_zh
   host-enclave-interaction_zh
   parameter-passing_zh
   memory-management_zh
   crypto-services-overview_zh
   sm2-sm3-sm4-support_zh
   data-sealing_zh
   api-reference_zh
   enclave-signing-process_zh
   attestation-mechanisms_zh
   performance-optimization_zh

.. seealso::
   
   - :doc:`../1-overview_zh` - Penglai系统概述
   - :doc:`../6-architecture-overview_zh` - 系统架构概览
   - :doc:`../7-enclave-concepts_zh` - 飞地技术概念
