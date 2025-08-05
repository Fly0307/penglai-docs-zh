版本兼容性
================

本文档涵盖了在不同OpenSBI版本、OpenEuler发行版和硬件配置下使用Penglai Enclave的兼容性要求和指南。理解这些兼容性要求将帮助您选择适当的组件，避免集成问题。

Penglai Enclave支持多个OpenSBI版本，每个版本有不同的要求和特性。

.. list-table:: OpenSBI版本兼容性
   :header-rows: 1
   :widths: 15 15 20 30 20

   * - OpenSBI版本
     - 目录
     - 支持的驱动程序
     - 交叉编译器路径
     - 备注
   * - 0.6
     - N/A（通过脚本）
     - 旧版驱动程序
     - riscv64-unknown-linux-gnu-
     - 旧版支持
   * - 0.9
     - opensbi-0.9
     - 旧版驱动程序（提交bb5021cd9f）
     - /home/penglai/toolchain-720/bin/riscv64-unknown-linux-gnu-
     - 推荐用于OpenEuler < 23
   * - 1.0
     - opensbi-1.0
     - 旧版驱动程序（提交bb5021cd9f）
     - /home/penglai/toolchain-720/bin/riscv64-unknown-linux-gnu-
     - 需要特定驱动程序版本
   * - 1.2
     - opensbi-1.2
     - 最新版penglai-enclave-driver
     - riscv64-unknown-linux-gnu-
     - 推荐用于OpenEuler >= 23
   * - 1.3
     - opensbi-1.3
     - 最新版penglai-enclave-driver
     - riscv64-unknown-linux-gnu-
     - 最新支持版本

构建过程差异
--------------

不同OpenSBI版本的构建过程略有不同：

.. code-block:: bash

   # 对于OpenSBI 0.9/1.0（OpenEuler < 23）
   cd opensbi-0.9
   mkdir -p build-oe/qemu-virt
   CROSS_COMPILE=/home/penglai/toolchain-720/bin/riscv64-unknown-linux-gnu- make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y FW_PAYLOAD_PATH=/path/to/Image
    
   # 对于OpenSBI 1.2/1.3（OpenEuler >= 23）
   cd opensbi-1.2
   mkdir -p build-oe/qemu-virt
   CROSS_COMPILE=riscv64-unknown-linux-gnu- make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y FW_PAYLOAD_PATH=/path/to/u-boot.bin -j$(nproc)

您可以使用提供的脚本来构建：

.. code-block:: bash

   ./scripts/build_opensbi.sh -v [opensbi版本] -k [openEuler版本]
   # 示例：./scripts/build_opensbi.sh -v 1.2 -k 2303

该脚本会根据您的OpenSBI和OpenEuler版本自动选择适当的构建参数。

OpenEuler兼容性
----------------

Penglai Enclave支持多种OpenEuler版本，设置要求有显著差异。

OpenEuler < 23（20.03, 22.03等）
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

对于旧版OpenEuler版本：

- **OpenSBI**：通常使用OpenSBI 0.9
- **U-Boot**：无需编译U-Boot
- **内核**：需要专门编译OpenEuler内核
- **QEMU版本**：≥ 5.2.0
- **驱动程序安装**：将编译好的驱动程序复制到虚拟机并安装

.. code-block:: bash

   # OpenEuler < 23与OpenSBI 0.9的示例构建命令
   ./docker_cmd.sh opensbi-0.9
   # 或手动构建：
   ./scripts/build_opensbi.sh -v 0.9 -k 2003

OpenEuler >= 23（23.03等）
~~~~~~~~~~~~~~~~~~~~~~~~~~~

对于新版OpenEuler版本：

- **OpenSBI**：通常使用OpenSBI 1.2
- **U-Boot**：需要编译U-Boot
- **内核**：在运行带有Penglai的OpenEuler后访问源代码
- **QEMU版本**：≥ 8.0（推荐）
- **驱动程序安装**：需要在虚拟机内编译驱动程序

.. code-block:: bash

   # OpenEuler >= 23与OpenSBI 1.2的示例构建命令
   ./docker_cmd.sh opensbi-1.2
   # 或手动构建：
   ./scripts/build_opensbi.sh -v 1.2 -k 2303

硬件兼容性
----------

硬件要求取决于您使用的OpenEuler版本：

.. list-table:: 硬件兼容性要求
   :header-rows: 1
   :widths: 25 25 50

   * - OpenEuler版本
     - 推荐QEMU版本
     - 备注
   * - ≤ 20.03
     - ≥ 5.2.0
     - 标准配置
   * - ≥ 22
     - ≥ 8.0.0
     - 推荐更高版本

对于真实硬件设备，Nuclei设备的Penglai在 `Nuclei Linux SDK <https://github.com/Nuclei-Software/nuclei-linux-sdk/tree/dev_flash_penglai_spmp>`_ 中维护。

驱动程序兼容性
---------------

Penglai Enclave驱动程序有不同的版本，对应特定的OpenSBI版本：

1. **对于OpenSBI 0.9和1.0**：
   - 使用在提交 `bb5021cd9f76d033d6e174b2b96bbc4503766385 <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/tree/bb5021cd9f76d033d6e174b2b96bbc4503766385>`_ 中的驱动程序

2. **对于OpenSBI 1.2及更高版本**：
   - 使用最新驱动程序版本
   - 享受修复睡眠功能的补丁，解决兼容性问题
   - 支持DKMS，便于内核模块管理

驱动程序安装方法
~~~~~~~~~~~~~~~~~~

手动安装
^^^^^^^^^

对于OpenEuler < 23：

.. code-block:: bash

   ./scripts/build_enclave_driver.sh
   # 复制到虚拟机
   scp -P 12055 penglai-enclave-driver/penglai.ko root@localhost:~/
   # 在虚拟机中
   insmod penglai.ko

对于OpenEuler >= 23：

.. code-block:: bash

   # 在虚拟机中，复制驱动程序源码后
   cd ~/penglai-enclave-driver
   sed -i 's|make -C ../openeuler-kernel/ ARCH=riscv M=$(PWD) modules|make -C /usr/lib/modules/$(shell uname -r)/build ARCH=riscv M=$(PWD) modules|' Makefile
   make -j$(nproc)
   insmod penglai.ko

DKMS安装（推荐用于新系统）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

项目现在支持DKMS，便于内核更新时的驱动程序管理：

.. code-block:: bash

   # 首先安装DKMS
   dnf install -y dkms
    
   # 使用DKMS安装驱动程序
   cd ~/penglai-enclave-driver
   dkms add -m penglai -v 1.0
   dkms build -m penglai -v 1.0
   dkms install -m penglai -v 1.0

这允许驱动程序在内核更新时自动重建。

补丁兼容性
----------

有几个补丁可用于解决兼容性问题：

1. **openEuler-Penglai-supports-20210707.patch**：
   - 为openEuler的OpenSBI添加Penglai支持

2. **large-demo-supports-20211026.patch**：
   - 运行大型演示（如TensorFlow）时需要
   - 修改mmzone.h中的MAX_ORDER以支持更大的内存分配

3. **sleeping-fix-20240126.patch**：
   - 修复与睡眠功能的兼容性问题
   - 将内存分配从GFP_KERNEL/GFP_HIGHUSER改为GFP_ATOMIC
   - 在OpenSBI 1.2中正确对齐内存大小

4. **add-support-for-DKMS-20240320.patch**：
   - 添加DKMS支持，便于自动驱动程序更新
   - 使驱动程序更兼容内核更新

版本选择指南
-------------

以下是选择适当组件的快速参考：

.. mermaid::

   flowchart TD
       A[选择组件] --> B{OpenEuler版本?}
       B -->|< 23.03| C[使用OpenSBI 0.9]
       B -->|>= 23.03| D[使用OpenSBI 1.2]
       C --> E[无需U-Boot]
       D --> F[编译U-Boot]
       E --> G[QEMU >= 5.2.0]
       F --> H[QEMU >= 8.0]
       G --> I[使用特定驱动程序提交]
       H --> J[使用最新驱动程序]
       I --> K[运行Penglai]
       J --> K

常见兼容性问题及解决方案
------------------------

1. 内存分配失败
~~~~~~~~~~~~~~~~~

**症状**：创建安全区时系统挂起或崩溃。

**解决方案**：应用sleeping-fix补丁，将内存分配从GFP_KERNEL/GFP_HIGHUSER改为GFP_ATOMIC，以防止在原子上下文中潜在睡眠。

2. 大型演示失败
~~~~~~~~~~~~~~~~

**症状**：运行大型演示（如TensorFlow）时内存分配失败。

**解决方案**：应用large-demo-supports补丁，增加mmzone.h中的MAX_ORDER。

3. 内核模块在更新后不兼容
~~~~~~~~~~~~~~~~~~~~~~~~~

**症状**：内核更新后驱动程序无法加载。

**解决方案**：使用支持DKMS的驱动程序，该驱动程序会随内核更新自动重建。

4. OpenSBI和驱动程序版本不匹配
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**症状**：系统崩溃或无法创建安全区。

**解决方案**：确保您使用的驱动程序版本与OpenSBI版本相匹配：

- 对于OpenSBI 0.9/1.0：使用提交bb5021cd9f76d033d6e174b2b96bbc4503766385中的驱动程序
- 对于OpenSBI 1.2+：使用最新驱动程序版本

未来兼容性
----------

Penglai项目在不断演进。对于更高级的功能和未来的兼容性，请参考 `Penglai-TVM <https://github.com/Penglai-Enclave/Penglai-Enclave-TVM>`_ 项目，该项目包括额外的功能，如安全区间通信、安全存储和影子分叉。

.. seealso::
   
   - :doc:`3-installation-requirements_zh` - 系统安装要求
   - :doc:`4-running-with-qemu_zh` - QEMU运行指南
   - :doc:`9-penglai-enclave-driver_zh` - 驱动程序详细信息

.. list-table:: 版本兼容性概览
   :header-rows: 1
   :widths: 25 20 20 35

   * - OpenEuler版本
     - OpenSBI版本
     - QEMU版本要求
     - 特殊说明
   * - 20.03及更早
     - 0.9
     - ≥ 5.2.0
     - 使用旧工具链，需要预构建内核
   * - 20.03及更早
     - 1.0
     - ≥ 5.2.0
     - 使用旧工具链，需要预构建内核
   * - 20.03及更早
     - 1.2
     - ≥ 5.2.0
     - 使用标准工具链，需要预构建内核
   * - 23.03及更新
     - 1.2
     - ≥ 8.0.0
     - 使用标准工具链，需要U-Boot
   * - 23.03及更新
     - 1.3
     - ≥ 8.0.0
     - 使用标准工具链，需要U-Boot

OpenSBI版本差异
==================

OpenSBI 0.9
------------------

- **工具链** ：需要特定的RISC-V工具链位于 ``/home/penglai/toolchain-720/bin/``
- **有效负载** ：直接使用Linux内核镜像
- **构建命令** ：

.. code-block:: bash

   CROSS_COMPILE=/home/penglai/toolchain-720/bin/riscv64-unknown-linux-gnu- \
   make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y \
   FW_PAYLOAD_PATH=/home/penglai/penglai-enclave/Image

OpenSBI 1.0
------------------

- 与0.9版本类似，但包含一些错误修复和改进
- 使用相同的工具链和构建过程

OpenSBI 1.2
------------------

- **工具链** ：使用标准RISC-V工具链 ``riscv64-unknown-linux-gnu-``
- **有效负载** ：

  - OpenEuler < 23：使用Linux内核镜像
  - OpenEuler ≥ 23：使用U-Boot二进制文件

- **构建命令** ：

.. code-block:: bash

   # 对于OpenEuler < 23
   CROSS_COMPILE=riscv64-unknown-linux-gnu- \
   make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y \
   FW_PAYLOAD_PATH=/home/penglai/penglai-enclave/Image

   # 对于OpenEuler ≥ 23
   CROSS_COMPILE=riscv64-unknown-linux-gnu- \
   make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y \
   FW_PAYLOAD_PATH=/home/penglai/penglai-enclave/u-boot/u-boot.bin

OpenSBI 1.3
------------------

- 最新版本，包含最新的功能和安全改进
- 仅支持OpenEuler 23.03及更新版本
- 使用与1.2相同的构建过程

OpenEuler版本差异
==================

OpenEuler 20.03及更早版本
--------------------------

**特点：**

- 需要预构建Linux内核
- 飞地驱动在宿主环境中构建
- 使用 ``fw_payload.elf`` 格式

**构建流程：**

1. 构建OpenEuler内核
2. 构建带Penglai支持的OpenSBI
3. 构建飞地驱动
4. 复制文件到虚拟机

**QEMU命令格式：**

.. code-block:: bash

   qemu-system-riscv64 -nographic -machine virt -smp 4 -m 2G \
     -kernel ./opensbi-X.Y/build-oe/qemu-virt/platform/generic/firmware/fw_payload.elf \
     -drive file=openEuler-2003-qemu-riscv64.qcow2,format=qcow2,id=hd0 \
     -device virtio-blk-device,drive=hd0 \
     -device virtio-net-device,netdev=usernet \
     -netdev user,id=usernet,hostfwd=tcp::12055-:22 \
     -append 'root=/dev/vda1 rw console=ttyS0 ...' \
     -bios none

OpenEuler 23.03及更新版本
--------------------------

**特点：**

- 使用U-Boot作为启动加载器
- 飞地驱动在虚拟机内构建
- 使用 ``fw_payload.bin`` 格式
- 需要更新的QEMU版本

**构建流程：**

1. 构建U-Boot
2. 构建带Penglai支持的OpenSBI
3. 在虚拟机内构建飞地驱动

**QEMU命令格式：**

.. code-block:: bash

   qemu-system-riscv64 -nographic -machine virt -smp 4 -m 2G \
     -bios ./opensbi-X.Y/build-oe/qemu-virt/platform/generic/firmware/fw_payload.bin \
     -drive file=openEuler-2303-qemu-riscv64.qcow2,format=qcow2,id=hd0 \
     -device virtio-blk-device,drive=hd0 \
     -device virtio-net-device,netdev=usernet \
     -netdev user,id=usernet,hostfwd=tcp::12055-:22 \
     -device qemu-xhci -usb -device usb-kbd -device usb-tablet

工具链要求
==================

旧工具链（OpenSBI 0.9/1.0）
----------------------------

- 位置： ``/home/penglai/toolchain-720/bin/``
- 前缀： ``riscv64-unknown-linux-gnu-``
- 在Docker镜像中预配置

标准工具链（OpenSBI 1.2+）
----------------------------

- 系统标准位置
- 前缀： ``riscv64-unknown-linux-gnu-``
- 通过包管理器或手动安装

磁盘镜像要求
==================

OpenEuler 20.03镜像
--------------------

- 文件名： ``openEuler-2003-qemu-riscv64.qcow2``
- 来源：项目提供的链接
- 默认凭据：root/openEuler12#$

OpenEuler 23.03镜像
--------------------

- 文件名： ``openEuler-2303-qemu-riscv64.qcow2``
- 来源：openEuler官方镜像
- 下载链接：

.. code-block:: bash

   wget https://mirror.iscas.ac.cn/openeuler-sig-riscv/openEuler-RISC-V/preview/openEuler-23.03-V1-riscv64/QEMU/openEuler-23.03-V1-base-qemu-preview.qcow2.zst

迁移指南
==================

从旧版本迁移到新版本
----------------------

1. **备份现有配置** ：保存当前的构建脚本和配置
2. **更新镜像** ：下载新的OpenEuler镜像
3. **重新构建组件** ：使用新版本重新构建OpenSBI和驱动
4. **测试兼容性** ：验证飞地应用程序的兼容性

兼容性检查清单
==================

在部署前检查以下项目：

- [ ] OpenSBI版本与OpenEuler版本匹配
- [ ] QEMU版本满足最低要求
- [ ] 正确的工具链已安装
- [ ] 磁盘镜像文件名正确
- [ ] 所有依赖项已安装

故障排除
==================

常见兼容性问题
------------------

**问题：构建失败**

- 解决方案：检查工具链版本和路径

**问题：QEMU启动失败**

- 解决方案：验证QEMU版本和命令行参数

**问题：驱动加载失败**

- 解决方案：确保内核版本匹配

推荐配置
==================

对于新项目，推荐使用：

- **OpenEuler 23.03** 
- **OpenSBI 1.2或1.3**
- **QEMU 8.0+**

这种组合提供了最佳的功能支持和稳定性。

结论
==================

Penglai-Enclave-sPMP的版本兼容性设计考虑了不同部署环境的需求。通过支持多个版本组合，项目为用户提供了灵活的选择，同时确保了向后兼容性和前向发展的可能性。

选择合适的版本组合时，应考虑目标环境、性能要求和功能需求，并遵循本文档提供的指导原则。
