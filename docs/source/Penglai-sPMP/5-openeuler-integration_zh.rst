OpenEuler集成
==================

等级: 进阶

蓬莱飞地技术能够与OpenEuler无缝集成，为RISC-V平台提供安全的可信执行环境（TEE）。本指南将详细介绍在OpenEuler环境中设置、构建和运行蓬莱飞地的步骤，涵盖早期（23.03之前）和最新版本的OpenEuler。

集成概览
==================

蓬莱-飞地-sPMP通过多个组件协同工作与OpenEuler集成：

1. **带蓬莱扩展的OpenSBI** ：启动时加载的第一个固件，包含蓬莱的安全扩展
2. **OpenEuler内核** ：经过修改以支持蓬莱的安全特性
3. **蓬莱驱动模块** ：处理飞地管理的内核模块
4. **蓬莱SDK** ：用于开发和运行飞地应用的用户空间库

前置条件
==================

在开始OpenEuler集成之前，请确保您已安装：

- Docker（用于在隔离环境中构建组件）
- Git（用于源代码管理）
- RISC-V（RV64）的QEMU - OpenEuler 23.03之前版本需5.2.0+，23.03及以后版本需8.0.0+
- OpenEuler RISC-V磁盘镜像（可从官方镜像下载）

集成过程
==================

集成过程根据您的OpenEuler版本略有不同。我们将介绍两种方法。

1. 获取OpenEuler磁盘镜像
------------------------

下载适当的OpenEuler RISC-V磁盘镜像：

- 对于OpenEuler 23.03：

.. code-block:: bash

   wget https://mirror.iscas.ac.cn/openeuler-sig-riscv/openEuler-RISC-V/preview/openEuler-23.03-V1-riscv64/QEMU/openEuler-23.03-V1-base-qemu-preview.qcow2.zst
   unzstd openEuler-23.03-V1-base-qemu-preview.qcow2.zst
   mv openEuler-23.03-V1-base-qemu-preview.qcow2 openEuler-2303-qemu-riscv64.qcow2

- 对于OpenEuler 20.03，从仓库文档中提供的链接下载镜像。

2. 构建OpenEuler内核（适用于版本 < 23.03）
-----------------------------------------------------

对于23.03之前的OpenEuler版本，您需要构建支持蓬莱的OpenEuler内核：

.. code-block:: bash

   # 在Docker容器内
   ./scripts/build_euler_kernel.sh

该脚本执行以下关键操作：

- 应用OpenEuler RISC-V defconfig
- 构建支持RISC-V架构的内核
- 为飞地驱动集成做准备

对于23.03及以后的版本，内核开发包在VM内安装。

3. 构建带蓬莱支持的OpenSBI
--------------------------

OpenSBI是初始化硬件并启动系统的固件。为了蓬莱集成，我们构建一个带飞地支持的定制OpenSBI：

.. code-block:: bash

   # 对于OpenEuler < 23.03
   ./scripts/build_opensbi.sh -v 1.2 -k 2003
    
   # 对于OpenEuler ≥ 23.03
   ./scripts/build_opensbi.sh -v 1.2 -k 2303

该脚本自动处理不同的构建配置，基于：

1. OpenSBI版本（0.9、1.0或1.2）
2. OpenEuler内核版本

对于23.03之前的版本，它使用内核镜像作为有效负载构建OpenSBI。对于23.03及以后版本，它使用u-boot.bin作为有效负载。

4. 构建蓬莱飞地驱动
--------------------

对于OpenEuler版本 < 23.03
++++++++++++++++++++++++++++++

在VM外构建飞地驱动：

.. code-block:: bash

   ./docker_cmd.sh docker
   # 在docker镜像内
   ./scripts/build_enclave_driver.sh

这将在penglai-enclave-driver目录中构建 ``penglai.ko`` 内核模块。该模块稍后将被复制到VM中。

对于OpenEuler版本 ≥ 23.03
++++++++++++++++++++++++++++++

对于较新的OpenEuler版本，驱动在安装内核开发包后在VM内构建：

.. code-block:: bash

   # 在VM内
   dnf install -y kernel-devel kernel-source
   # 将驱动源复制到VM后
   cd ~/penglai-enclave-driver
   sed -i 's|make -C ../openeuler-kernel/ ARCH=riscv M=$(PWD) modules|make -C /usr/lib/modules/$(shell uname -r)/build ARCH=riscv M=$(PWD) modules|' Makefile
   make -j$(nproc)

5. 运行带蓬莱支持的OpenEuler
-------------------------------

仓库提供了一个便捷的脚本，用于在QEMU中运行带蓬莱装备的OpenSBI的OpenEuler：

.. code-block:: bash

   # 对于OpenEuler < 23.03 和 OpenSBI 1.2
   ./run_openeuler.sh -k 2003 -o 1.2
    
   # 对于OpenEuler ≥ 23.03 和 OpenSBI 1.2
   ./run_openeuler.sh -k 2303 -o 1.2

该脚本根据OpenEuler和OpenSBI版本自动配置适当的QEMU参数。对于23.03之前的版本，它使用fw_payload.elf；对于23.03及以后版本，它使用fw_payload.bin。

设置VM环境
==================

对于OpenEuler版本 < 23.03
----------------------------

VM启动后，将构建的飞地驱动和演示文件复制到VM中：

.. code-block:: bash

   # 在主机上
   scp -P 12055 penglai-enclave-driver/penglai.ko root@localhost:~/
   scp -P 12055 sdk/demo/host/host root@localhost:~/
   scp -P 12055 sdk/demo/prime/prime root@localhost:~/

默认登录凭据为：

- 用户名：root
- 密码：openEuler12#$

对于OpenEuler版本 ≥ 23.03
----------------------------

对于较新版本，将驱动源和演示文件复制到VM中：

.. code-block:: bash

   # 在主机上
   scp -P 12055 -r penglai-enclave-driver root@localhost:~/
   scp -P 12055 sdk/demo/host/host root@localhost:~/
   scp -P 12055 sdk/demo/prime/prime root@localhost:~/

然后在VM内按前述步骤构建驱动。

加载蓬莱驱动
==================

在OpenEuler VM内，加载蓬莱飞地驱动：

.. code-block:: bash

   # 在VM内
   cd ~/
   insmod penglai.ko

运行飞地应用
==================

加载驱动后，您可以运行演示飞地应用：

.. code-block:: bash

   # 在VM内
   ./host prime

``host`` 应用是一个飞地调用器，用于启动指定的飞地（本例中为质数计算器）。

集成架构
==================

.. mermaid::

   flowchart TB
    subgraph s1["主机系统"]
           A["带蓬莱扩展的OpenSBI"]
           B["OpenEuler内核"]
           C["蓬莱驱动 penglai.ko"]
           D["主机应用"]
           E["飞地应用,如Prime"]
     end
       A --> B
       B --> C
       C --> D
       C -.-> E
       D --> E

       style A fill:#f9f,stroke:#333,stroke-width:2px
       style C fill:#bbf,stroke:#333,stroke-width:2px
       style E fill:#bfb,stroke:#333,stroke-width:2px

版本兼容性矩阵
==================

.. list-table:: 版本兼容性
   :header-rows: 1
   :widths: 30 20 15 15 20

   * - OpenEuler版本
     - OpenSBI版本
     - QEMU版本
     - 构建方法
     - 驱动位置
   * - < 23.03（如20.03）
     - 0.9, 1.0, 1.2
     - ≥ 5.2.0
     - 外部构建
     - 在VM外构建，复制到VM内
   * - ≥ 23.03
     - 1.2
     - ≥ 8.0.0
     - VM内构建
     - 源代码复制到VM内，在VM内构建

故障排除
==================

- **驱动构建失败** ：确保使用正确的内核源路径。对于OpenEuler ≥ 23.03，修改Makefile指向 ``/usr/lib/modules/$(shell uname -r)/build/`` 。
- **QEMU错误** ：确保使用适合您OpenEuler版本的QEMU版本。
- **缺少内核头文件** ：在OpenEuler VM内，使用 ``dnf install -y kernel-devel kernel-source`` 安装内核开发包。
- **OpenSBI构建失败** ：验证您是否具有适合您OpenSBI版本的正确工具链。

下一步
==================

成功将蓬莱与OpenEuler集成后，您可以：

1. 使用蓬莱SDK开发您自己的安全飞地
2. 探索蓬莱-TVM仓库中的更多高级功能
3. 将蓬莱安全集成到您自己的OpenEuler上的RISC-V应用中
