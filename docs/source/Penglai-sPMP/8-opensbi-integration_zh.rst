OpenSBI集成
===========

OpenSBI（开放监督程序二进制接口）与Penglai飞地的集成是RISC-V平台Penglai可信执行环境（TEE）系统的基本组成部分。这种集成通过在固件层面直接实现飞地管理，利用RISC-V的物理内存保护（PMP）机制，使安全飞地功能得以实现。

在本文档中，我们将探讨Penglai如何扩展OpenSBI以提供安全飞地能力、涉及的组件以及如何构建和定制这种集成。

架构概述
--------

Penglai的OpenSBI集成遵循分层架构：

.. mermaid::

   graph TD
       A[Linux/openEuler OS] --> B[Penglai飞地驱动]
       B --> C[SBI调用]
       C --> D[OpenSBI固件]
       D --> E[安全监控程序SM]
       E --> F[物理内存保护]
       F --> G[RISC-V硬件]

该集成通过自定义的安全监控程序（SM）组件扩展OpenSBI，该组件使用RISC-V的PMP硬件机制管理飞地。这为飞地提供了硬件强制的隔离，而无需标准RISC-V PMP之外的特定硬件扩展。

关键组件
--------

1. Penglai的SBI扩展
^^^^^^^^^^^^^^^^^^^

Penglai通过两个自定义SBI扩展接口扩展OpenSBI：

1. **宿主扩展** （ ``ecall_penglai_host`` ）：提供宿主操作系统管理飞地的操作
2. **飞地扩展** （ ``ecall_penglai_enclave`` ）：提供飞地与外界交互的操作

这些扩展实现了标准接口，允许宿主操作系统和飞地通过SBI调用与OpenSBI通信。

参考：`sbi_ecall_penglai.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/lib/sbi/sbi_ecall_penglai.c>`_

2. SBI调用实现
^^^^^^^^^^^^^^

宿主扩展实现了几个关键的飞地生命周期管理函数：

- ``SBI_MM_INIT`` - 初始化飞地内存管理
- ``SBI_CREATE_ENCLAVE`` - 创建新飞地
- ``SBI_RUN_ENCLAVE`` - 运行飞地
- ``SBI_ATTEST_ENCLAVE`` - 为飞地生成证明
- ``SBI_STOP_ENCLAVE`` - 停止运行中的飞地
- ``SBI_RESUME_ENCLAVE`` - 恢复已停止的飞地
- ``SBI_DESTROY_ENCLAVE`` - 销毁飞地

这些操作允许宿主操作系统（通过内核驱动）以安全的方式创建和管理飞地。

参考：`sbi_ecall_penglai.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/lib/sbi/sbi_ecall_penglai.c>`_

3. 飞地结构
^^^^^^^^^^^

飞地由 ``enclave_t`` 结构表示，包含：

- 元数据，如飞地ID和状态
- 内存区域信息（地址和大小）
- 页表信息
- 用于证明的测量哈希
- 线程上下文信息

该结构维护了管理飞地资源和执行上下文所需的所有信息。

参考：`enclave.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/include/sm/enclave.h>`_

4. 基于PMP的内存隔离
^^^^^^^^^^^^^^^^^^^^

Penglai使用RISC-V的物理内存保护（PMP）机制来强制飞地与宿主之间的隔离。PMP配置包括：

- 受保护内存的地址范围
- 权限设置（读、写、执行）
- 操作模式（例如，TOR - 范围顶部）

当飞地运行时，PMP被配置为保护其内存区域，防止其他软件（包括宿主操作系统）访问。

参考：`pmp.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/include/sm/pmp.h>`_

版本支持与兼容性
----------------

Penglai支持多个版本的OpenSBI：

.. list-table:: OpenSBI版本支持
   :header-rows: 1
   :widths: 20 20 60

   * - OpenSBI版本
     - 目录
     - 备注
   * - 0.9
     - opensbi-0.9
     - 使用旧工具链
   * - 1.0
     - opensbi-1.0
     - 使用旧工具链
   * - 1.2
     - opensbi-1.2
     - 使用标准riscv64工具链
   * - 1.3
     - opensbi-1.3
     - 使用标准riscv64工具链

对于OpenSBI版本0.9和1.0，需要特定的旧工具链。对于版本1.2及以后，标准RISC-V工具链即可。

构建支持Penglai的OpenSBI
------------------------

前提条件
^^^^^^^^

在构建之前，请确保您已安装：

1. Docker（推荐用于一致的构建环境）
2. Git用于源代码管理
3. RISC-V工具链（如果在Docker外部构建）

构建过程
^^^^^^^^

构建过程根据OpenSBI版本和目标OpenEuler版本略有不同：

对于OpenSBI 0.9/1.0（OpenEuler < 23）：
+++++++++++++++++++++++++++++++++++++++

.. code-block:: bash

   docker run -v $(pwd):/home/penglai/penglai-enclave -w /home/penglai/penglai-enclave --rm -it fly0307/penglai-enclave:v0.5 bash
   cd /home/penglai/penglai-enclave/opensbi-0.9
   mkdir -p build-oe/qemu-virt
   CROSS_COMPILE=/home/penglai/toolchain-720/bin/riscv64-unknown-linux-gnu- make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y FW_PAYLOAD_PATH=/home/penglai/penglai-enclave/Image

对于OpenSBI 1.2+（OpenEuler ≥ 23）：
+++++++++++++++++++++++++++++++++++++++

.. code-block:: bash

   docker run -v $(pwd):/home/penglai/penglai-enclave -w /home/penglai/penglai-enclave --rm -it fly0307/penglai-enclave:v0.5 bash
   cd /home/penglai/penglai-enclave/opensbi-1.2
   mkdir -p build-oe/qemu-virt
   CROSS_COMPILE=riscv64-unknown-linux-gnu- make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y FW_PAYLOAD_PATH=/home/penglai/penglai-enclave/u-boot/u-boot.bin -j$(nproc)

使用简化的构建脚本
^^^^^^^^^^^^^^^^^^

为方便起见，您可以使用提供的构建脚本：

.. code-block:: bash

   # 对于OpenSBI 0.9与OpenEuler 20.03
   ./docker_cmd.sh opensbi-0.9
    
   # 对于OpenSBI 1.2与OpenEuler 23.03
   ./docker_cmd.sh opensbi-1.2
    
   # 对于自定义配置
   ./docker_cmd.sh docker
   ./scripts/build_opensbi.sh -v 1.2 -k 2303

OpenSBI集成工作原理
-------------------

SBI调用流程
^^^^^^^^^^^

当宿主操作系统想要管理飞地时，遵循以下序列：

.. mermaid::

   sequenceDiagram
       participant 应用程序
       participant Penglai驱动
       participant Linux内核
       participant OpenSBI-SM
       participant 硬件

       应用程序->>Penglai驱动: ioctl(ENCLAVE_CREATE)
       Penglai驱动->>Linux内核: SBI调用
       Linux内核->>OpenSBI-SM: ecall(SBI_EXT_PENGLAI_HOST, SBI_CREATE_ENCLAVE)
       OpenSBI-SM->>OpenSBI-SM: sbi_ecall_penglai_host_handler()
       OpenSBI-SM->>OpenSBI-SM: sm_create_enclave()
       OpenSBI-SM->>硬件: 配置PMP
       OpenSBI-SM-->>Linux内核: 返回飞地ID
       Linux内核-->>Penglai驱动: 返回状态
       Penglai驱动-->>应用程序: 返回状态

OpenSBI中的安全监控程序（SM）处理SBI调用，相应配置PMP硬件，并维护飞地状态。

飞地转换
^^^^^^^^

宿主与飞地上下文之间的转换由SBI扩展处理程序管理：

1. **宿主到飞地** ：当调用 ``SBI_RUN_ENCLAVE`` 时，SM保存宿主上下文，为飞地配置PMP，并将控制权转移至飞地入口点。
2. **飞地到宿主** ：当飞地调用 ``SBI_EXIT_ENCLAVE`` 或 ``SBI_ENCLAVE_OCALL`` 时，SM保存飞地上下文，重新配置PMP以保护飞地内存但允许宿主访问其自身内存，并将控制权返回给宿主。

参考：`sbi_ecall_penglai.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/lib/sbi/sbi_ecall_penglai.c>`_

定制OpenSBI集成
---------------

如果您需要扩展或修改Penglai OpenSBI集成：

1. **添加新的SBI调用** ：在 ``sbi_ecall_penglai.c`` 中扩展宿主或飞地处理函数
2. **修改PMP配置** ：更新SM实现中的PMP相关函数
3. **支持新硬件** ：根据目标硬件的能力调整PMP配置

在进行修改后，按照上述构建说明重新构建OpenSBI。

结论
----

OpenSBI与Penglai飞地的集成为实现RISC-V平台上运行可信应用提供了安全基础。通过扩展OpenSBI以包含飞地管理功能并利用RISC-V的PMP机制，Penglai在不需特定硬件扩展的情况下实现了硬件强制的隔离。

该集成设计灵活，支持多个版本的OpenSBI和不同的OpenEuler版本，适用于各种部署场景。

下一步
------

- 了解 :doc:`9-penglai-enclave-driver_zh` 以进行内核级集成
- 探索 :doc:`10-spmp-implementation_zh` 以获取更多内存保护细节
- 查看 :doc:`11-version-compatibility_zh` 以确保系统兼容性
