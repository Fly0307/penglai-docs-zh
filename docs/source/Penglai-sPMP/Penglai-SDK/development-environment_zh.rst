开发环境设置
=============

设置您的Penglai SDK开发环境涉及配置适当的交叉编译工具链、构建SDK组件以及设置签名工具。本指南将引导您完成每个步骤，以确保顺畅的开发体验。

前置条件
---------

在开始使用Penglai SDK之前，请确保您的开发机器上已安装以下前置条件：

.. list-table::
   :widths: 20 60
   :header-rows: 1

   * - 要求
     - 详情
   * - RISC-V工具链
     - ``riscv64-unknown-linux-gnu-`` 交叉编译工具链
   * - OpenSSL
     - 版本3.0.0或更高，支持SM2（用于签名飞地）
   * - Make
     - GNU Make构建工具
   * - Git
     - 版本控制系统，用于克隆仓库

参考：`app.mk <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/app.mk>`_, `Makefile <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/Makefile>`_

安装方法
---------

您有两种设置开发环境的选择：

选项1：Docker环境（推荐给初学者）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Penglai提供了一个预装所有必要工具的Docker环境。这是最简单的入门方式。

1. 在您的宿主机上安装Docker

2. 克隆Penglai仓库：

   .. code-block:: bash

       git clone https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP.git
       cd Penglai-Enclave-sPMP

3. 构建并运行Docker容器：

   .. code-block:: bash

       # 按照Penglai仓库中的Docker设置说明操作

选项2：手动安装
^^^^^^^^^^^^^^^^

如果您更喜欢手动设置环境：

1. 安装RISC-V交叉编译工具链：

   .. code-block:: bash

       # 对于Ubuntu/Debian
       sudo apt-get install gcc-riscv64-unknown-linux-gnu

2. 安装OpenSSL 3.0.0或更高版本，支持SM2：

   .. code-block:: bash

       # 安装步骤取决于您的操作系统
       # 对于Ubuntu 22.04+：
       sudo apt-get install libssl-dev

3. 克隆Penglai SDK仓库：

   .. code-block:: bash

       git clone https://github.com/Penglai-Enclave/penglai-sdk.git
       cd penglai-sdk

4. 对于openEuler环境，运行编译器前缀替换脚本：

   .. code-block:: bash

       ./replace_compiler_prefix.sh

构建SDK
--------

设置好环境后：

1. 构建SDK组件：

   .. code-block:: bash

       # 设置SDK路径环境变量
       export PENGLAI_SDK=$(pwd)
        
       # 构建SDK
       make -j8

2. 自定义内存分配（可选）：
   如果您的应用程序需要更多内存，可以自定义 ``brk_size`` 和 ``mmap_size`` ：

   .. code-block:: bash

       PENGLAI_SDK=$(pwd) CUSTOM_BRK_SIZE=4096*256 CUSTOM_MMAP_SIZE=4096*8192 make -j8

参考：`musl.config.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/docs/musl.config.md>`_

设置签名工具
-------------

飞地在执行前必须进行签名。要设置签名工具：

1. 构建签名工具：

   .. code-block:: bash

       chmod +x ./build_sign_tool.sh
       ./build_sign_tool.sh

2. 生成SM2密钥对（如果需要）：

   .. code-block:: bash

       # 生成SM2椭圆曲线参数
       openssl genpkey -genparam -algorithm EC -out ecp.pem \
           -pkeyopt ec_paramgen_curve:sm2 \
           -pkeyopt ec_param_enc:named_curve
        
       # 使用SM2参数生成私钥
       openssl genpkey -paramfile ecp.pem -out SM2PrivateKey.pem
        
       # 从私钥生成公钥
       openssl ec -in SM2PrivateKey.pem -pubout -out SM2PublicKey.pem

参考：`penglai_sign_tool.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai_sign_tool.md>`_

环境验证
---------

通过构建和运行示例应用程序来验证您的开发环境是否正确设置：

1. 构建演示应用程序：

   .. code-block:: bash

       cd demo/count
       make

2. 签名飞地：

   .. code-block:: bash

       cd ../../sign_tool
       ./penglai_sign sign -enclave ../demo/count/count -key SM2PrivateKey.pem -out ../demo/count/count-signed

3. 运行演示（在RISC-V系统上）：

   .. code-block:: bash

       # 将签名的飞地和宿主二进制文件复制到您的RISC-V系统
       ./host count-signed

如果演示运行成功，您的开发环境已正确设置。

常见问题排查
-------------

编译器未找到
^^^^^^^^^^^^^

如果您遇到关于RISC-V编译器未找到的错误，请确保：

- RISC-V工具链已正确安装
- 工具链在您的PATH中
- 对于openEuler，您已运行 ``replace_compiler_prefix.sh`` 脚本

签名问题
^^^^^^^^^

如果您在飞地签名时遇到错误：

- 验证是否安装了支持SM2的OpenSSL 3.0.0+
- 检查您的密钥是否为正确的格式（PEM）

内存限制
^^^^^^^^^

如果您的应用程序因内存相关错误而崩溃：

- 尝试按照"构建SDK"部分中的描述增加 ``brk_size`` 和 ``mmap_size``

下一步
-------

现在您的开发环境已设置好，您可以：

- 学习如何 :doc:`running-demo-apps_zh`
- 探索 :doc:`host-enclave-interaction_zh`
- 根据 ``demo/`` 目录中的示例构建您自己的飞地
   make linux

构建工具
~~~~~~~~

.. code-block:: bash

   sudo apt install build-essential cmake git

Penglai系统
~~~~~~~~~~~

首先需要安装和配置Penglai-Enclave-sPMP系统：

.. code-block:: bash

   git clone https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP.git
   cd Penglai-Enclave-sPMP
   # 按照项目README进行编译和安装

环境变量
--------

设置必要的环境变量：

.. code-block:: bash

   export PENGLAI_SDK=/path/to/penglai-sdk
   export RISCV=/opt/riscv
   export PATH=$RISCV/bin:$PATH

验证安装
--------

验证工具链是否正确安装：

.. code-block:: bash

   riscv64-unknown-linux-gnu-gcc --version

编译SDK
-------

.. code-block:: bash

   cd penglai-sdk
   make clean
   make -j$(nproc)

开发工具推荐
------------

- **代码编辑器**：VS Code, Vim, Emacs
- **调试工具**：GDB for RISC-V
- **版本控制**：Git

.. seealso::
   
   - :doc:`quick-start_zh` - 快速入门指南
   - :doc:`running-demo-apps_zh` - 运行演示应用
