快速入门
========

本指南将帮助您快速上手Penglai SDK，这是一个用于在RISC-V平台上创建可信执行环境（TEE）应用程序的开发工具包。通过本指南，您将了解如何构建和运行您的第一个飞地应用程序。

什么是Penglai SDK？
-------------------

Penglai SDK提供了用于开发使用Penglai TEE的应用程序的工具和库。该SDK允许您：

- 创建在系统其余部分隔离运行的 secure enclaves
- 开发与这些飞地交互的宿主应用程序
- 在宿主和飞地之间安全地传递数据

前置条件
--------

在开始之前，您需要：

- RISC-V开发环境（本地或使用交叉编译）
- 在目标系统上安装Penglai TEE

理解飞地应用程序
----------------

在Penglai中，应用程序由两部分组成：

1. **宿主应用程序**：在不受信任的环境中运行，管理飞地生命周期
2. **飞地应用程序**：在受信任的环境中运行，执行安全操作

.. code-block::mermaid

   flowchart LR
    subgraph 宿主应用程序
        A[宿主应用程序]
    end

    subgraph 飞地
        B[飞地]
    end

    A -->|创建| B
    A -->|传递数据到| B
    B -->|返回结果到| A
    A -->|销毁| B

构建您的第一个飞地
------------------

让我们一步步创建一个简单的飞地应用程序：

1. 创建目录结构
^^^^^^^^^^^^^^^

例如，在 ``demo`` 目录中创建一个名为 ``hello_world`` 的目录：

.. code-block:: text

   demo/
   └── hello_world/
       ├── hello_world.c
       └── Makefile

2. 编写飞地代码
^^^^^^^^^^^^^^^

创建 ``hello_world.c`` 文件，包含以下代码：

.. code-block:: c

   #include "eapp.h"
   #include "print.h"
    
   int EAPP_ENTRY main() {
       unsigned long * args;
       EAPP_RESERVE_REG;
       
       eapp_print("Hello, Penglai Enclave World!\n");
       
       EAPP_RETURN(0);
   }

这个简单的飞地打印一条消息并返回。

3. 创建Makefile
^^^^^^^^^^^^^^^

在您的 ``hello_world`` 目录中创建一个Makefile：

.. code-block:: makefile

   APP = hello_world
   APP_C_SRCS = hello_world.c
   EXTRA_CLEAN = $(APP).dump
   include $(PENGLAI_SDK)/app.mk

4. 更新主演示Makefile
^^^^^^^^^^^^^^^^^^^^^

修改 ``demo/Makefile`` 以包含您的新目录：

.. code-block:: makefile

   # 添加到'all'目标：
   make -C hello_world
    
   # 添加到'clean'目标：
   make -C hello_world clean

5. 构建SDK
^^^^^^^^^^

从SDK根目录运行以下命令：

.. code-block:: bash

   PENGLAI_SDK=$(pwd) make -j8

这将构建所有示例，包括您新的 ``hello_world`` 飞地。

6. 运行您的飞地
^^^^^^^^^^^^^^^

将编译后的飞地文件复制到目标机器并运行：

.. code-block:: bash

   ./host hello_world

这使用默认的宿主应用程序来运行您的飞地。

向飞地传递参数
--------------

要在宿主和飞地之间传递数据，您需要：

1. 定义一个共享数据结构
2. 使用不受信任的内存进行数据交换

以下是一个简化示例：

1. 定义共享结构
^^^^^^^^^^^^^^^

创建一个头文件（``arguments.h``），宿主和飞地都可以包含：

.. code-block:: c

   typedef struct {
       int input_value;   // [in]  从宿主到飞地的值
       int result;        // [out] 从飞地到宿主的结果
   } enclave_args_t;

2. 更新飞地以处理参数
^^^^^^^^^^^^^^^^^^^^^

在您的飞地代码中：

.. code-block:: c

   #include "arguments.h"
   #include "eapp.h"
   #include "print.h"
    
   int EAPP_ENTRY main() {
       unsigned long * args;
       EAPP_RESERVE_REG;
       
       enclave_args_t protected_args;
       
       // 从不受信任的内存复制参数到飞地内存
       memcpy(&protected_args, (const void *)DEFAULT_UNTRUSTED_PTR, 
              sizeof(enclave_args_t));
              
       // 处理数据
       protected_args.result = protected_args.input_value * 2;
       
       // 将结果复制回不受信任的内存
       memcpy((void *)DEFAULT_UNTRUSTED_PTR, &protected_args, 
              sizeof(enclave_args_t));
       
       EAPP_RETURN(0);
   }

3. 创建自定义宿主应用程序
^^^^^^^^^^^^^^^^^^^^^^^^^

对于一个传递参数的宿主应用程序：

.. code-block:: c

   #include "arguments.h"
   #include "penglai-enclave.h"
    
   void run_enclave_with_args(struct PLenclave *enclave) {
       // 为通信分配不受信任的内存
       uint8_t* untrusted_mem = (uint8_t*)malloc(DEFAULT_UNTRUSTED_SIZE);
       enclave_args_t args = {.input_value = 42, .result = 0};
       
       // 将输入复制到不受信任的内存
       memcpy(untrusted_mem, &args, sizeof(args));
       
       // 设置飞地参数
       enclave->user_param.untrusted_mem_ptr = (unsigned long)untrusted_mem;
       enclave->user_param.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;
       
       // 运行飞地
       PLenclave_run(enclave);
       
       // 处理结果
       enclave_args_t *results = (enclave_args_t *)untrusted_mem;
       printf("输入: %d, 结果: %d\n", args.input_value, results->result);
       
       free(untrusted_mem);
   }
    
   // 实现宿主应用程序的其余部分...

下一步
------

现在您已经构建并运行了您的第一个飞地：

1. **探索演示**：查看 ``demo/`` 目录中的示例，了解更高级的功能
2. **了解安全功能**：理解认证和密封功能
3. **构建更复杂的应用程序**：创建具有宿主和飞地之间更复杂通信的应用程序

对于更高级的使用，您还可以查看secGear，它提供了一个统一的开发框架，支持包括Penglai在内的不同TEE平台。

.. seealso::
   
   - :doc:`understanding-enclaves_zh` - 理解飞地
   - :doc:`development-environment_zh` - 开发环境设置
   - :doc:`parameter-passing_zh` - 参数传递详解
