安装要求
==================

本指南概述了成功构建和运行Penglai Enclave sPMP所需的系统要求、依赖项和先决条件。了解这些要求将确保安装过程顺利进行，无论您是在设置开发环境还是准备部署。

硬件要求
==================

- **架构** ：兼容RISC-V (RV64)的系统
- **内存** ：建议最小2GB RAM（4GB+以获得最佳性能）
- **存储** ：至少10GB的空闲空间用于构建和运行环境

对于物理硬件，Nuclei设备的Penglai在 `Nuclei Linux SDK <https://github.com/Nuclei-Software/nuclei-linux-sdk/tree/dev_flash_penglai_spmp>`_ 中维护。

软件先决条件
==================

- **Docker** ：用于构建Penglai组件

  - 项目使用 ``fly0307/penglai-enclave:v0.5`` Docker镜像
  - 所有构建操作均设计在此容器环境中运行

- **RISC-V的QEMU** ：

  - 对于OpenEuler ≤ 20.03：版本≥ 5.2.0
  - 对于OpenEuler ≥ 22：推荐版本≥ 8.0
  - 安装说明： `QEMU文档 <https://wiki.qemu.org/Documentation/Platforms/RISCV>`_

- **Git** ：用于克隆仓库和管理子模块

版本兼容性矩阵
==================

Penglai的要求因您计划使用的OpenEuler和OpenSBI版本而异。

.. list-table:: 版本兼容性
   :header-rows: 1
   :widths: 30 20 50

   * - OpenEuler版本
     - OpenSBI版本
     - 特殊要求
   * - < 23（例如20.03）
     - 0.9, 1.0
     - 早期版本的Penglai enclave驱动程序（提交 `bb5021c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/tree/bb5021cd9f76d033d6e174b2b96bbc4503766385>`_ ）
   * - < 23（例如20.03）
     - 1.2
     - 最新Penglai enclave驱动程序
   * - ≥ 23（例如23.03）
     - 1.2
     - 必须编译U-Boot，最新Penglai enclave驱动程序

工具链要求
==================

不同组件根据版本需要特定的工具链：

- RISC-V GNU工具链： ``riscv64-unknown-linux-gnu-``
- 对于OpenSBI > 1.0：使用标准工具链位置

  - 对于OpenSBI ≤ 1.0：工具链位于 ``/home/penglai/toolchain-720/bin/riscv64-unknown-linux-gnu-``

资源要求
==================

磁盘镜像
------------------

您需要适合您版本的OpenEuler磁盘镜像：

- **OpenEuler 23.03** ：

  - 下载URL： `openEuler-23.03-V1-riscv64 <https://mirror.iscas.ac.cn/openeuler-sig-riscv/openEuler-RISC-V/preview/openEuler-23.03-V1-riscv64/QEMU/>`_
  - 特定文件： ``openEuler-23.03-V1-base-qemu-preview.qcow2.zst``
  - 提取后重命名为： ``openEuler-2303-qemu-riscv64.qcow2``

- **OpenEuler 20.03** ：

  - 下载URL： `openEuler 20.03 <http://pan.sjtu.edu.cn/web/share/4440d1d40d859f141d9e6cf18b89bb4d>`_
  - 重命名为： ``openEuler-2003-qemu-riscv64.qcow2``

命名约定很重要，因为脚本会自动查找具有特定命名模式的文件。

组件特定要求
==================

OpenSBI
------------------

- **源码** ：包含在仓库中（ ``opensbi-0.9`` ， ``opensbi-1.0`` ， ``opensbi-1.2`` ， ``opensbi-1.3`` ）
- **构建依赖** ：RISC-V GNU工具链，Linux内核镜像
- **固件输出** ：将生成 ``fw_payload.elf`` 或 ``fw_payload.bin`` ，具体取决于OpenEuler版本

Penglai Enclave驱动程序
------------------------

- **源码** ：位于 ``penglai-enclave-driver/`` 目录
- **依赖** ：已编译的Linux内核
- **输出** ： ``penglai.ko`` 内核模块

构建过程依赖
------------------

完整构建过程存在组件间的依赖关系：

.. mermaid::

   flowchart TB
           subgraph subgraph1[仅适用于OpenEuler ≥ 23]
               A[构建U-Boot] --> B[构建OpenEuler内核]
           end
           C[Git克隆仓库] --> B
           subgraph subgraph2[适用于OpenEuler ≥ 23]
               B --> D[构建带Penglai支持的OpenSBI]
               D --> E[在QEMU中运行OpenEuler]
           end
           subgraph subgraph3[适用于OpenEuler < 23]
               B --> F[构建Penglai驱动模块]
               E --> F
           end
           F --> G[构建Penglai SDK]

参考： `build_enclave_driver.sh <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/scripts/build_enclave_driver.sh>`_ , `build_opensbi.sh <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/scripts/build_opensbi.sh>`_

硬件特定要求
==================

虽然Penglai主要设计用于QEMU进行开发和测试，但它也可以在物理RISC-V硬件上运行：

- **Nuclei设备** ：通过 `Nuclei Linux SDK <https://github.com/Nuclei-Software/nuclei-linux-sdk/tree/dev_flash_penglai_spmp>`_ 支持
- **内存要求** ：物理系统应至少有4GB RAM

Docker环境细节
==================

Docker容器提供了完整的构建环境，包括：

- 预配置的RISC-V工具链
- OpenSBI、Linux内核和Penglai组件的构建依赖
- 适当的环境变量

使用Docker环境：

.. code-block:: bash

   # 交互式shell
   ./docker_cmd.sh docker
    
   # 构建OpenSBI 0.9
   ./docker_cmd.sh opensbi-0.9
    
   # 构建OpenSBI 1.2
   ./docker_cmd.sh opensbi-1.2

网络要求
==================

- **互联网访问** ：用于下载Docker镜像和OpenEuler磁盘镜像
- QEMU环境将主机端口12055的SSH转发到客户机端口22，允许远程访问虚拟机

下一步
==================

在确保满足所有要求后，请继续阅读 :doc:`2-quick-start_zh` 指南或 :doc:`4-running-with-qemu_zh` 以获取详细的设置说明。
