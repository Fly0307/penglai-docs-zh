开发环境设置
=============

本文档详细介绍如何设置Penglai SDK的开发环境。

系统要求
--------

- **操作系统**：Linux (推荐Ubuntu 20.04或更高版本)
- **架构**：支持RISC-V的系统
- **内存**：至少8GB RAM
- **存储**：至少20GB可用空间

必需工具
--------

RISC-V工具链
~~~~~~~~~~~~

安装RISC-V交叉编译工具链：

.. code-block:: bash

   # Ubuntu/Debian
   sudo apt install gcc-riscv64-linux-gnu

   # 或从源码编译
   git clone https://github.com/riscv/riscv-gnu-toolchain
   cd riscv-gnu-toolchain
   ./configure --prefix=/opt/riscv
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
