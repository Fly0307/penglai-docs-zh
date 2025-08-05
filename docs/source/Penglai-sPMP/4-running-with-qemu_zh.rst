使用QEMU运行
==================

本指南介绍如何使用 QEMU 运行 Penglai Enclave。QEMU 是一款多功能的模拟器，可以模拟 RISC-V 硬件。通过 QEMU，可以在不需要物理 RISC-V 硬件的情况下，便捷地测试和开发 Penglai Enclave。

前置条件
==================

在用 QEMU 运行 Penglai Enclave 之前，请确保具备以下条件：

- **Docker** ：用于在提供的开发环境中构建组件
- **Git** ：用于克隆仓库及其子模块
- **QEMU for RISC-V (RV64)** ：推荐使用版本 ≥ 8.0（版本 ≥ 5.2.0 适用于较旧的 OpenEuler 版本）
- **磁盘空间** ：至少 10GB 的空闲空间用于构建和磁盘镜像

硬件要求
------------------

- **CPU** ：推荐多核处理器（构建过程使用并行编译）
- **RAM** ：至少 4GB 可用（2GB 分配给 QEMU 虚拟机）
- **磁盘** ：推荐使用 SSD 以提高构建性能

构建过程概览
==================

使用 QEMU 运行 Penglai 需要构建或获取以下组件：

1. OpenEuler 磁盘镜像
2. 支持 Penglai 的 OpenSBI
3. Penglai Enclave 驱动
4. Penglai SDK（用于开发 Enclave 应用）

构建过程会根据所使用的 OpenEuler 版本略有不同。

设置 OpenEuler 磁盘镜像
=======================

首先，下载适当的 OpenEuler 磁盘镜像：

对于 OpenEuler 23.03（或更新版本）：
====================================

.. code-block:: bash

   wget https://mirror.iscas.ac.cn/openeuler-sig-riscv/openEuler-RISC-V/preview/openEuler-23.03-V1-riscv64/QEMU/openEuler-23.03-V1-base-qemu-preview.qcow2.zst
   unzstd openEuler-23.03-V1-base-qemu-preview.qcow2.zst
   mv openEuler-23.03-V1-base-qemu-preview.qcow2 openEuler-2303-qemu-riscv64.qcow2

对于 OpenEuler 20.03：
----------------------

从提供的链接下载镜像并重命名为预期格式：

.. code-block:: bash

   # 从 http://pan.sjtu.edu.cn/web/share/4440d1d40d859f141d9e6cf18b89bb4d 下载
   mv openEuler-preview.riscv64.qcow2 openEuler-2003-qemu-riscv64.qcow2

构建 OpenSBI 支持 Penglai
===========================

OpenSBI（开放监管二进制接口）作为 RISC-V 系统的固件，在我们的案例中，它与 Penglai Enclave 支持集成。不同版本的 OpenEuler 需要不同的构建方法：

对于 OpenEuler < 23.03（例如 20.03）：
-------------------------------------------------

.. code-block:: bash

   # 使用 docker_cmd.sh 脚本助手构建 OpenSBI 0.9
   ./docker_cmd.sh opensbi-0.9
    
   # 或者构建 OpenSBI 1.2
   ./docker_cmd.sh opensbi-1.2

或者手动执行过程：

.. code-block:: bash

   # 首先将内核 Image 复制到根目录
   cp openeuler-kernel/arch/riscv/boot/Image .
    
   # 然后构建 OpenSBI
   docker run -v $(pwd):/home/penglai/penglai-enclave -w /home/penglai/penglai-enclave --rm -it fly0307/penglai-enclave:v0.5 bash
   cd /home/penglai/penglai-enclave/opensbi-0.9
   mkdir -p build-oe/qemu-virt
   CROSS_COMPILE=/home/penglai/toolchain-720/bin/riscv64-unknown-linux-gnu- make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y FW_PAYLOAD_PATH=/home/penglai/penglai-enclave/Image

对于 OpenEuler ≥ 23.03：
--------------------------

.. code-block:: bash

   ./docker_cmd.sh opensbi-1.2

或者手动：

.. code-block:: bash

   docker run -v $(pwd):/home/penglai/penglai-enclave -w /home/penglai/penglai-enclave --rm -it fly0307/penglai-enclave:v0.5 bash
   cd /home/penglai/penglai-enclave/opensbi-1.2
   rm -rf build-oe/qemu-virt
   mkdir -p build-oe/qemu-virt
   CROSS_COMPILE=riscv64-unknown-linux-gnu- make O=build-oe/qemu-virt PLATFORM=generic FW_PAYLOAD=y FW_PAYLOAD_PATH=/home/penglai/penglai-enclave/u-boot/u-boot.bin -j$(nproc)

主要区别在于，对于 OpenEuler ≥ 23.03，OpenSBI 使用 U-Boot 作为有效载荷，而旧版本直接使用内核 Image。

构建 Penglai Enclave 驱动
===========================

Penglai Enclave 驱动是一个内核模块，提供 Linux 内核与 Penglai Enclave 之间的接口。

对于 OpenEuler < 23.03：
--------------------------

.. code-block:: bash

   ./docker_cmd.sh docker
   # 在 Docker 容器中：
   ./scripts/build_enclave_driver.sh

这将生成 ``penglai.ko`` 文件，位于 ``penglai-enclave-driver`` 目录中。

对于 OpenEuler ≥ 23.03：
--------------------------

你需要首先启动 OpenEuler 虚拟机，然后在虚拟机内编译驱动。这将在下面的"运行和使用 Penglai"部分中介绍。

构建 Penglai SDK
==================

Penglai SDK 提供用于开发 Enclave 应用的库和工具：

.. code-block:: bash

   # 首先获取 SDK 子模块
   git submodule update --init --recursive
    
   # 构建 SDK
   ./docker_cmd.sh docker
   # 在 Docker 容器中：
   cd sdk
   PENGLAI_SDK=$(pwd) make -j8

使用 QEMU 运行
==================

现在所有组件都已构建完毕，你可以使用 QEMU 运行支持 Penglai 的 OpenEuler。仓库提供了一个便捷的脚本：

.. code-block:: bash

   # 通用语法
   ./run_openeuler.sh -k [openEuler 版本] -o [opensbi 版本]
    
   # 对于 OpenEuler 20.03 和 OpenSBI 1.2
   ./run_openeuler.sh -k 2003 -o 1.2
    
   # 对于 OpenEuler 23.03 和 OpenSBI 1.2
   ./run_openeuler.sh -k 2303 -o 1.2

理解 QEMU 配置
==================

让我们检查用于不同 OpenEuler 版本的 QEMU 配置：

对于 OpenEuler < 23.03：
--------------------------

.. code-block:: bash

   qemu-system-riscv64 -nographic -machine virt \
       -smp 4 -m 2G \
       -kernel ./opensbi-X.Y/build-oe/qemu-virt/platform/generic/firmware/fw_payload.elf \
       -drive file=openEuler-XXXX-qemu-riscv64.qcow2,format=qcow2,id=hd0 \
       -object rng-random,filename=/dev/urandom,id=rng0 \
       -device virtio-rng-device,rng=rng0 \
       -device virtio-blk-device,drive=hd0  \
       -device virtio-net-device,netdev=usernet \
       -netdev user,id=usernet,hostfwd=tcp::12055-:22 \
       -append 'root=/dev/vda1 rw console=ttyS0 systemd.default_timeout_start_sec=600 selinux=0 highres=off mem=4096M earlycon' \
       -bios none

对于 OpenEuler ≥ 23.03：
--------------------------

.. code-block:: bash

   qemu-system-riscv64 -nographic -machine virt \
       -smp 4 -m 2G \
       -bios ./opensbi-X.Y/build-oe/qemu-virt/platform/generic/firmware/fw_payload.bin \
       -drive file=openEuler-XXXX-qemu-riscv64.qcow2,format=qcow2,id=hd0 \
       -object rng-random,filename=/dev/urandom,id=rng0 \
       -device virtio-rng-device,rng=rng0 \
       -device virtio-blk-device,drive=hd0  \
       -device virtio-net-device,netdev=usernet \
       -netdev user,id=usernet,hostfwd=tcp::12055-:22 \
       -device qemu-xhci -usb -device usb-kbd -device usb-tablet

主要区别在于：

- 新版本使用 ``-bios`` 而不是 ``-kernel`` 参数
- 新版本使用 ``fw_payload.bin`` 而不是 ``fw_payload.elf``
- 新版本包含 USB 支持和键盘、平板设备
- 新版本不使用内核命令行 (``-append``)

在运行的虚拟机中使用 Penglai
=============================

启动 OpenEuler 后，按照以下步骤使用 Penglai Enclave：

对于 OpenEuler < 23.03：
--------------------------

1. **加载 Penglai 驱动** ：

   .. code-block:: bash

      insmod /path/to/penglai.ko
      
2. **运行 Penglai 示例应用** ：

   .. code-block:: bash

      # 导航到包含示例的目录
      cd /path/to/sdk/examples
       
      # 运行一个示例 Enclave 应用
      ./host/host.bin ./enclave/enclave.bin

对于 OpenEuler ≥ 23.03：
--------------------------

1. **在虚拟机内构建 Penglai 驱动** ：

   .. code-block:: bash

      # 安装必要的包
      yum install -y git make gcc kernel-devel
       
      # 克隆仓库
      git clone https://github.com/Fly0307/Penglai-Enclave-sPMP.git
      cd Penglai-Enclave-sPMP/penglai-enclave-driver
       
      # 构建驱动
      make
       
      # 加载驱动
      insmod penglai.ko
      
2. **构建和运行 Penglai 应用** （与上一步类似）

常见问题排查
==================

QEMU 版本问题
------------------

如果遇到 QEMU 相关问题，确保你的版本兼容：

- 对于 OpenEuler ≤ 20.03：QEMU 版本 ≥ 5.2.0 应该可以工作
- 对于 OpenEuler ≥ 22：推荐使用 QEMU 版本 ≥ 8.0

OpenSBI 构建失败
------------------

如果 OpenSBI 构建失败：

1. 确保使用适用于所选 OpenSBI 版本的正确交叉编译器
2. 确保内核 Image 正确复制到预期位置
3. 对于 OpenSBI 1.2 和 OpenEuler ≥ 23.03，确保 U-Boot 正确构建

内核模块加载问题
------------------

如果 Penglai 驱动加载失败：

1. 检查内核日志消息： ``dmesg | tail``
2. 验证驱动是否针对运行中的内核版本构建： ``uname -r``
3. 尝试在运行的虚拟机内重新构建驱动

后续步骤
==================

成功使用 QEMU 运行 Penglai 后，可以考虑：

1. **开发 Enclave 应用** 使用 Penglai SDK
2. **探索 Enclave 间通信** （在 TVM 版本中可用）
3. **通过驱动配置自定义安全功能**
4. **在可用的情况下测试真实硬件**

对于更高级的功能，可以考虑切换到 `Penglai-TVM <https://github.com/Penglai-Enclave/Penglai-Enclave-TVM>`_ 仓库，该仓库提供额外的功能，如安全存储和影子分叉。
