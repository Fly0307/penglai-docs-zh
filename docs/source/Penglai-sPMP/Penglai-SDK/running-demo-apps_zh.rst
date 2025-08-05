运行演示应用
=============

本指南将指导您运行Penglai SDK中包含的演示应用程序。这些演示展示了Penglai可信执行环境（TEE）的多种功能，是开发您自己的飞地应用程序的绝佳起点。

可用演示
---------

Penglai SDK包含多个演示应用程序，展示了飞地功能的不同方面：

.. list-table::
   :widths: 15 35 40
   :header-rows: 1

   * - 演示类别
     - 示例
     - 目的
   * - 基本功能
     - prime, count
     - 展示基本飞地操作
   * - 密码学
     - aes, crypt, gm_test_enclaves
     - 在飞地中展示密码学操作
   * - 内存操作
     - mem
     - 展示飞地中的内存管理
   * - 参数传递
     - hello_arguement
     - 展示如何在主机和飞地之间传递数据
   * - 数据保护
     - seal_data
     - 展示数据密封功能
   * - 特殊功能
     - deadloop, host_stop_and_destroy
     - 展示飞地生命周期管理

参考：`Makefile <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/Makefile>`_

前置条件
---------

在运行演示之前，请确保您已：

1. 设置了Penglai开发环境
2. 构建了Penglai SDK
3. 访问运行Penglai启用内核的RISC-V系统或VM

构建演示
---------

演示使用SDK的构建系统进行构建。每个演示都有自己的Makefile，其中包含来自SDK的常见构建规则。

要一次性构建所有演示：

.. code-block:: bash

    # 在penglai-sdk目录下
    PENGLAI_SDK=$(pwd) make -j8

要构建特定演示：

.. code-block:: bash

    # 在penglai-sdk目录下
    cd demo/prime
    PENGLAI_SDK=../../ make

这将生成飞地二进制文件（例如， ``prime`` ）在演示的目录中。

运行演示
---------

运行飞地演示需要两个组件：

1. 创建和管理飞地的主机应用程序
2. 包含受信任代码的飞地二进制文件

对于大多数简单演示，您可以使用SDK提供的通用主机应用程序：

.. code-block:: bash

    # 在目标系统上
    ./host prime

此命令加载 ``prime`` 飞地并运行它。

简单演示示例：Prime
--------------------

让我们通过"prime"演示作为一个简单示例：

1. prime演示计算一个数是否有质因数。
2. 飞地代码定义在 ``demo/prime/prime.c`` 中。
3. 运行时，它在安全飞地中执行 ``prime_loop`` 函数。

.. mermaid::

    sequenceDiagram
        participant 主机应用程序
        participant Prime飞地

        主机应用程序->>Prime飞地: 创建飞地
        主机应用程序->>Prime飞地: 验证飞地
        主机应用程序->>Prime飞地: 运行飞地
        Prime飞地->>Prime飞地: 执行prime_loop()
        Prime飞地->>主机应用程序: 返回结果
        主机应用程序->>主机应用程序: 显示结果

要运行prime演示：

.. code-block:: bash

    ./host prime

预期输出：

.. code-block::

    host:1: 飞地验证
    [在此显示飞地的哈希值]
    host:1: 飞地运行
    Prime正在运行

参考：`prime.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/prime/prime.c>`_

带参数的演示：hello_arguement
------------------------------

``hello_arguement`` 演示展示了如何在主机和飞地之间传递参数：

1. 它在 ``arguements.h`` 中定义了一个包含输入和输出参数的结构。
2. 主机用输入值（A=1, B=2）初始化此结构。
3. 飞地计算C=A+B并设置其名称。
4. 主机在飞地执行后读取结果。

要运行此演示：

.. code-block:: bash

    cd demo/hello_arguement/host
    ./host ../enclave/prime

预期输出：

.. code-block::

    host:1: 飞地运行
    1 + 2 = 3
    飞地名称：Penglai-Prime

参考：`arguements.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/arguements.h>`_, `host.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/host/host.c>`_

在主机和飞地之间传递参数
-------------------------

主机和飞地之间的参数传递通过称为"不受信任内存"的共享内存区域完成。这是飞地编程中的一个关键概念：

1. 主机为参数结构分配内存
2. 主机初始化输入参数
3. 主机将内存指针传递给飞地
4. 飞地读取输入并将输出写入此内存
5. 主机在飞地执行后读取输出

.. mermaid::

    graph LR
        subgraph Enclave
            C[飞地内存]
            D[飞地代码]
        end
        subgraph Host
            A[主机内存]
            B[主机代码]
        end

        E[不受信任内存]
        
        B --> E
        E --> B

        E --> C
        C --> E

参考：`hello_arguement/host/host.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/host/host.c>`_

运行密码学演示
---------------

Penglai SDK包含多个展示密码学操作的演示：

1. **AES演示**：在飞地内展示AES加密/解密

   .. code-block:: bash

       ./host aes

2. **GM测试飞地**：测试中国密码学标准（SM2, SM3, SM4）

   .. code-block:: bash

       ./host test_sm2
       ./host test_sm4_cbc
       ./host test_sm4_ocb
       ./host test_random

参考：`demo/gm_test_enclaves <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/gm_test_enclaves>`_

数据密封示例
-------------

``seal_data`` 演示展示了如何使用密封保护静态数据：

.. code-block:: bash

    ./host seal_data

此演示使用飞地特定密钥加密数据，以便只能由同一飞地或授权飞地访问。

参考：`seal_data.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/seal_data/seal_data.c>`_

创建您自己的演示
-----------------

要创建您自己的飞地应用程序：

1. 在 ``demo/`` 文件夹中创建一个新目录
2. 创建您的飞地C文件（例如， ``my_enclave.c`` ）
3. 创建一个类似于现有演示的Makefile
4. 将您的演示添加到主 ``demo/Makefile``
5. 使用 ``make`` 构建您的演示
6. 使用 ``./host my_enclave`` 运行它

编写飞地代码时的要点：

- 使用 ``EAPP_ENTRY`` 标记入口函数
- 使用 ``EAPP_RESERVE_REG`` 保存寄存器值
- 使用 ``EAPP_RETURN(value)`` 从飞地返回
- 包含必要的头文件（ ``eapp.h`` , ``print.h`` ）

最小飞地的示例结构：

.. code-block:: c

    #include "eapp.h"
    #include "print.h"
     
    int my_function(unsigned long * args)
    {
      eapp_print("我的飞地在运行\n");
      // 您的代码在此
      EAPP_RETURN(0);
    }
     
    int EAPP_ENTRY main(){
      unsigned long * args;
      EAPP_RESERVE_REG;
      my_function(args);
    }

运行多线程飞地
---------------

您可以通过指定线程数来并行运行同一飞地的多个实例：

.. code-block:: bash

    ./host my_enclave 4  # 运行4个my_enclave实例

这对于测试您的飞地在并发执行下的性能和稳定性非常有用。

参考：`host.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/host/host.c>`_

结论
-----

Penglai SDK提供的演示应用程序为飞地功能提供了宝贵的示例。通过研究和扩展这些演示，您可以使用Penglai TEE开发自己的安全应用程序。从像 ``prime`` 这样的简单演示开始，逐步过渡到更复杂的演示，以便您熟悉飞地概念和编程模式。

对于更高级的开发，可以考虑使用README中提到的secGear框架，它为不同TEE实现提供了更高层次的飞地开发抽象。
