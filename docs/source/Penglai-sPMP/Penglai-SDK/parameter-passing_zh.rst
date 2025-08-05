参数传递
===========

*7 分钟等级: 进阶*

在可信计算中，宿主应用程序与飞地之间的安全通信至关重要。本指南解释了如何在Penglai中通过共享内存和适当的数据编组来在宿主和飞地之间传递参数。

参数传递机制
--------------

在Penglai中，参数是通过一个称为 **非信任内存** 的指定内存区域在宿主应用程序和飞地之间传递的。这个共享内存区域允许双向通信，使得输入参数可以传递到飞地，输出结果可以返回到宿主。

参数传递工作流程
^^^^^^^^^^^^^^^^^

.. mermaid::

    sequenceDiagram
        participant 宿主
        participant 非信任内存
        participant 飞地

        宿主->>宿主: 定义参数结构
        宿主->>宿主: 分配非信任内存
        宿主->>非信任内存: 复制输入参数
        宿主->>飞地: 使用非信任内存指针运行飞地
        飞地->>非信任内存: 读取输入参数
        飞地->>飞地: 处理数据
        飞地->>非信任内存: 写入结果
        非信任内存->>宿主: 从飞地返回
        宿主->>非信任内存: 读取结果

此过程确保了安全的数据交换，同时保持了飞地的隔离特性。

定义参数结构
--------------

传递参数的第一步是定义一个宿主和飞地都能理解的结构。该结构应包含输入和输出参数的字段。

以下是hello_arguement演示中的示例结构：

.. code-block:: c

    typedef struct _get_name_t
    {
        int A;                  // [in] 数字A 
        int B;                  // [in] 数字B
        int C;                  // [out] 数字C = A + B
        char enclave_name[20];  // [out] 
    } get_name_t;

此结构清晰地标记了哪些字段是输入（ ``[in]`` ）和哪些是输出（ ``[out]`` ），使得接口自文档化。

参考：`arguements.h#L13-L20 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/arguements.h#L13-L20>`_

宿主端实现
-----------

在宿主端，您需要：

1. 分配非信任内存
2. 初始化输入参数
3. 将内存传递给飞地
4. 在飞地执行后读取输出参数

以下是示例中的实现方式：

.. code-block:: c

    void run_enclave_with_args(struct PLenclave *enclave)
    {
      uint8_t* untrusted_mem_extent = NULL;
      get_name_t arguement;
     
      // 初始化输入参数
      arguement.A = 1;
      arguement.B = 2;
      
      // 分配非信任内存
      untrusted_mem_extent = (uint8_t*)malloc(DEFAULT_UNTRUSTED_SIZE);
      
      // 将参数复制到非信任内存
      memcpy(untrusted_mem_extent, &arguement, sizeof(arguement));
     
      // 在飞地参数中设置非信任内存指针
      enclave->user_param.untrusted_mem_ptr = (unsigned long)untrusted_mem_extent;
      enclave->user_param.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;
      
      // 运行飞地
      PLenclave_run(enclave);
     
      // 在飞地返回后从非信任内存读取结果
      get_name_t *args_after_run = (get_name_t *)untrusted_mem_extent;
      printf("1 + 2 = %d\n", args_after_run->C);
      printf("飞地名称: %s\n", args_after_run->enclave_name);
    }

关键点：

- 使用 ``malloc(DEFAULT_UNTRUSTED_SIZE)`` 为非信任内存区域分配内存
- 在将结构复制到非信任内存之前，先初始化输入值
- 通过 ``enclave->user_param`` 将非信任内存指针和大小提供给飞地
- 在飞地运行后，通过将非信任内存指针强制转换为我们的结构类型来访问结果

参考：`host.c#L13-L38 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/host/host.c#L13-L38>`_

飞地端实现
-----------

在飞地端，您需要：

1. 访问非信任内存
2. 将输入数据复制到安全的飞地内存
3. 处理数据
4. 将结果写回非信任内存

以下是飞地中的实现方式：

.. code-block:: c

    int EAPP_ENTRY main(){
        unsigned long * args;
        EAPP_RESERVE_REG;
     
        eapp_print("Penglai飞地正在运行\n");
     
        get_name_t arguement_protected;
        char name[] = "Alice的飞地";
        
        if(sizeof(get_name_t) > DEFAULT_UNTRUSTED_SIZE){
            eapp_print("要复制的尺寸大于非信任内存大小\n");
            EAPP_RETURN(0);
        }
     
        // 从非信任内存获取参数到安全内存
        memcpy(&arguement_protected, (const void *)DEFAULT_UNTRUSTED_PTR, sizeof(get_name_t));
        eapp_print("参数A: %d, 参数B:%d\n", arguement_protected.A, arguement_protected.B);
     
        // 处理参数
        arguement_protected.C = arguement_protected.A + arguement_protected.B;
        memset(arguement_protected.enclave_name, 0, sizeof(arguement_protected.enclave_name));
        memcpy(&arguement_protected.enclave_name, name, sizeof(name));
     
        // 将结果写回非信任内存
        memcpy((void *)DEFAULT_UNTRUSTED_PTR, &arguement_protected, sizeof(get_name_t));
     
        EAPP_RETURN(0);
    }

关键点：

- 飞地通过预定义的 ``DEFAULT_UNTRUSTED_PTR`` 常量访问非信任内存
- 我们首先将数据从非信任内存复制到飞地内的受保护堆变量
- 处理后，我们将结果写回非信任内存
- 飞地验证结构大小是否超过 ``DEFAULT_UNTRUSTED_SIZE`` 以保障安全

参考：`prime.c#L9-L36 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/enclave/prime.c#L9-L36>`_

关键常量和参数
---------------

在使用Penglai中的参数传递时，您会遇到以下重要参数：

.. list-table::
   :widths: 40 60
   :header-rows: 1

   * - 参数
     - 描述
   * - ``DEFAULT_UNTRUSTED_PTR``
     - 预定义常量，表示非信任内存映射到飞地内的地址
   * - ``DEFAULT_UNTRUSTED_SIZE``
     - 为非信任内存分配的默认大小
   * - ``enclave->user_param.untrusted_mem_ptr``
     - 宿主端用于设置非信任内存指针的字段
   * - ``enclave->user_param.untrusted_mem_size``
     - 宿主端用于设置非信任内存大小的字段

最佳实践
---------

1. **定义清晰的接口**：清晰地文档化哪些结构字段是输入，哪些是输出。
2. **验证输入大小**：始终检查结构大小是否不超过分配的非信任内存大小。
3. **将数据复制到受保护内存**：不要直接在非信任内存上操作；始终先将数据复制到飞地受保护的内存。
4. **清理输入**：验证所有输入，以防止安全漏洞。
5. **清除敏感数据**：使用后清空非信任内存中的任何敏感数据。
6. **检查返回值**：始终检查飞地操作的返回值，以便优雅地处理错误。

结论
-----

Penglai中的参数传递为宿主应用程序和飞地之间的双向通信提供了一种简单而安全的方法。通过遵循定义共享结构、分配非信任内存以及正确地在信任和非信任区域之间复制数据的模式，您可以构建既保持飞地隔离特性又允许必要数据交换的安全应用程序。

hello_arguement演示是一个优秀的参考实现，可以根据您的特定应用需求进行适配。
