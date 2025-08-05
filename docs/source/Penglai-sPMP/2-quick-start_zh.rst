快速入门
========

本指南将帮助您快速设置Penglai-Enclave-sPMP，这是一个用于RISC-V的安全可信执行环境（TEE），并运行您的第一个飞地应用程序。我们将逐步介绍看到Penglai运行所需的最少步骤。

在开始之前，请确保您的系统已安装以下内容：

- `Docker <https://docs.docker.com/get-docker/>`_ （用于构建环境）
- Git（用于下载代码）
- QEMU for RISC-V（RV64）版本≥8.0推荐

  - 从 `QEMU网站 <https://www.qemu.org/>`_ 下载
  - 按照 `RISC-V说明 <https://wiki.qemu.org/Documentation/Platforms/RISCV>`_ 进行构建

第1步：克隆仓库
---------------

.. code-block:: bash

   git clone https://github.com/Fly0307/Penglai-Enclave-sPMP.git
   cd Penglai-Enclave-sPMP
   git submodule update --init --recursive

此命令克隆仓库并初始化构建所需的所有子模块。

第2步：下载openEuler镜像
------------------------

下载将作为您的测试环境的openEuler磁盘镜像：

.. code-block:: bash

   # 适用于openEuler 23.03（推荐）
   wget https://mirror.iscas.ac.cn/openeuler-sig-riscv/openEuler-RISC-V/preview/openEuler-23.03-V1-riscv64/QEMU/openEuler-23.03-V1-base-qemu-preview.qcow2.zst
   unzstd openEuler-23.03-V1-base-qemu-preview.qcow2.zst
   mv openEuler-23.03-V1-base-qemu-preview.qcow2 openEuler-2303-qemu-riscv64.qcow2

命名约定很重要！脚本期望文件名格式为 ``openEuler-{version}-qemu-riscv64.qcow2`` ，其中 ``{version}`` 与您在构建命令中指定的版本匹配。

第3步：构建带Penglai支持的OpenSBI
---------------------------------

构建带Penglai支持的OpenSBI最简单的方法是使用提供的Docker容器和脚本：

.. code-block:: bash

   # 为OpenEuler >= 23.03构建u-boot（如果使用OpenEuler < 23则跳过）
   ./docker_cmd.sh docker
   cd ./u-boot
   make qemu-riscv64_smode_defconfig
   make ARCH=riscv CROSS_COMPILE=riscv64-unknown-linux-gnu- -j$(nproc)
   exit
   
   # 构建OpenSBI
   ./docker_cmd.sh opensbi-1.2

这将构建带Penglai支持的OpenSBI v1.2，兼容最新的openEuler版本。

第4步：运行带Penglai支持的openEuler
-----------------------------------

现在是启动带Penglai支持的openEuler VM的时候了：

.. code-block:: bash

   ./run_openeuler.sh -k 2303 -o 1.2

这将启动QEMU并使用openEuler 23.03镜像和OpenSBI v1.2。登录用户名为 ``root`` ，密码为 ``openEuler12#$`` 。

第5步：准备内核模块环境
-----------------------

登录到VM后，安装内核开发包：

.. code-block:: bash

   # 在VM内
   dnf install -y kernel-devel kernel-source

这提供了构建Penglai驱动程序所需的内核头文件。

第6步：复制并构建Penglai驱动程序
--------------------------------

在VM外的新的终端窗口中，将必要的文件复制到VM：

.. code-block:: bash

   # 从主机复制到VM
   scp -P 12055 -r penglai-enclave-driver root@localhost:~/
   scp -P 12055 sdk/demo/host/host root@localhost:~/
   scp -P 12055 sdk/demo/prime/prime root@localhost:~/

现在切换回VM终端以构建和加载驱动程序：

.. code-block:: bash

   # 在VM内
   cd ~/penglai-enclave-driver
   # 修改源路径以匹配安装的内核头文件
   sed -i 's|make -C ../openeuler-kernel/ ARCH=riscv M=$(PWD) modules|make -C /usr/lib/modules/$(shell uname -r)/build ARCH=riscv M=$(PWD) modules|' Makefile > /dev/null 2>&1
   make -j$(nproc)
   insmod penglai.ko

第7步：运行您的第一个飞地应用程序
---------------------------------

驱动程序加载后，您现在可以运行您的第一个飞地应用程序：

.. code-block:: bash

   # 在VM内
   cd ~/
   ./host prime

``host`` 程序将加载并执行 ``prime`` 飞地，展示Penglai的基本功能。您应该看到显示飞地初始化和执行的输出。

openEuler < 23的快速入门
------------------------

如果您使用的是旧版本的openEuler（< 23），过程略有不同：

1. **构建OpenSBI:**

   .. code-block:: bash

      ./docker_cmd.sh opensbi-0.9

2. **运行VM:**

   .. code-block:: bash

      ./run_openeuler.sh -k 2003 -o 0.9

3. **将文件复制到VM:**

   .. code-block:: bash

      scp -P 12055 penglai-enclave-driver/penglai.ko root@localhost:~/
      scp -P 12055 sdk/demo/host/host root@localhost:~/
      scp -P 12055 sdk/demo/prime/prime root@localhost:~/

4. **在VM内:**

   .. code-block:: bash

      insmod penglai.ko
      ./host prime

下一步是什么？
--------------

现在您已成功设置并运行了Penglai-Enclave-sPMP，您可以：

1. 探索 ``sdk`` 目录中的SDK，了解如何构建您自己的飞地应用程序
2. 查看 ``sdk/demo/`` 中的其他演示应用程序
3. 对于更高级的功能（飞地间通信、安全存储等），探索 `Penglai-TVM仓库 <https://github.com/Penglai-Enclave/Penglai-Enclave-TVM>`_
