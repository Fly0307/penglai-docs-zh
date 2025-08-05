性能优化
========

性能优化是使用Penglai Enclave开发安全和高效应用程序的关键方面。本指南探讨了优化TEE应用程序的关键策略，重点在于减少开销的同时保持安全保证。

在深入探讨优化策略之前，了解在使用可信执行环境（TEE）时固有的性能挑战非常重要：

1. **上下文切换开销**：每次在不受信任的主机和安全的enclave之间切换都会因安全检查和状态管理而产生显著开销。
2. **内存限制**：Enclave在有限的内存资源下运行，必须谨慎管理。
3. **数据传输成本**：在不受信任和受信任的世界之间移动数据会引入延迟。
4. **加密操作**：如证明和封存等安全操作会增加计算开销。

主机-Enclave交互优化
--------------------

最小化上下文切换
^^^^^^^^^^^^^^^^

每次调用 ``PLenclave_run()`` 都会触发具有显著开销的上下文切换。最有效的优化是减少这些切换。

.. code-block:: c

    // 低效：多次单独的enclave调用
    PLenclave_run(enclave); // 第一个操作
    PLenclave_run(enclave); // 第二个操作
    PLenclave_run(enclave); // 第三个操作
     
    // 高效：将操作批量到一个enclave调用中
    // 实现一个执行所有三个操作的enclave函数
    PLenclave_run(enclave); // 单次调用执行所有操作

这种模式在演示应用程序中可见，其中操作被分组在单个enclave入口点内。
参考：`host.c#L57-L63 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/host/host.c>`_

优化参数传递
^^^^^^^^^^^^

数据通过不受信任的内存区域在主机和enclave之间交换。高效地组织这些数据对性能至关重要。

.. code-block:: c

    // 来自hello_arguement演示
    void run_enclave_with_args(struct PLenclave *enclave)
    {
      uint8_t* untrusted_mem_extent = NULL;
      get_name_t arguement;
     
      // 初始化输入参数
      arguement.A = 1;
      arguement.B = 2;
      untrusted_mem_extent = (uint8_t*)malloc(DEFAULT_UNTRUSTED_SIZE);
      memcpy(untrusted_mem_extent, &arguement, sizeof(arguement));
     
      // 通过不受信任的内存传递参数
      enclave->user_param.untrusted_mem_ptr = (unsigned long)untrusted_mem_extent;
      enclave->user_param.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;
      
      PLenclave_run(enclave);
    }

**优化技巧：**

1. **对齐数据结构** 到缓存行边界（通常为64字节），以避免缓存行分裂。
2. **最小化复制** ，通过组织数据以允许在可能的情况下进行原地处理。
3. **仅分配所需内存** - 当你只需要一小部分时，不要分配 ``DEFAULT_UNTRUSTED_SIZE`` 。

参考：`demo/hello_arguement/host/host.c#L12-L31 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/host/host.c>`_

内存管理优化
------------

Enclave内存布局
^^^^^^^^^^^^^^^

Enclave内存布局对性能有直接影响：

.. code-block::

    /***********************/
    /*                     */
    /*                     */
    /***********************/  /*0x1000000000 + 2*4096*/
    /*    不受信任内存    */
    /***********************/  /*0x1000000000*/
    /*                     */
    /***********************/  /*brk + 16*4096*/
    /*        堆         */
    /***********************/  /*brk*/
    /*      代码与数据    */
    /***********************/  /*0x1000*/

**优化策略：**

1. **高效使用堆**：在enclave内最小化堆分配 - 优先使用栈分配临时数据。
2. **内存重用**：为频繁分配/释放的对象实现对象池。
3. **尽可能预分配**：在enclave启动时初始化数据结构，而不是在关键操作期间。

参考：`lib/app/include/eapp.h#L3-L17 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h>`_

缓冲区管理
^^^^^^^^^^

在使用不受信任的内存缓冲区时：

.. code-block:: c

    // 一次性预分配缓冲区并重用，而不是
    // 为每次操作分配/释放
    uint8_t* untrusted_buffer = (uint8_t*)malloc(buffer_size);
     
    // 使用同一缓冲区进行多次操作
    for (int i = 0; i < num_operations; i++) {
      // 准备操作数据缓冲区
      prepare_buffer(untrusted_buffer, i);
      
      // 使用同一缓冲区运行enclave
      enclave->user_param.untrusted_mem_ptr = (unsigned long)untrusted_buffer;
      PLenclave_run(enclave);
      
      // 处理结果
      process_results(untrusted_buffer);
    }
     
    // 仅清理一次
    free(untrusted_buffer);

这种方法减少了内存分配开销并提高了缓存局部性。

计算优化
--------

CPU密集型操作
^^^^^^^^^^^^^

对于如素数计算示例的CPU密集型操作：

.. code-block:: c

    // 原始实现
    int prime_loop(int num)
    {
      unsigned long count;
      int i;
      for(i = 2; i < num; i++)
      {
        if (num % i == 0)
          count++;
      }
      return count;
    }

**优化策略：**

1. **算法优化**：对于素数检查，实现更高效的算法（例如，试除法到平方根，埃拉托斯特尼筛法）。
2. **循环优化**：在适用的情况下展开循环或使用向量化。
3. **利用SIMD指令** ，在可用时进行并行计算。

参考：`demo/prime/prime.c#L4-L13 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/prime/prime.c>`_

并行化策略
----------

Penglai SDK支持同时运行多个enclave，这可以用于性能提升：

.. code-block:: c

    // 来自host.c的示例，创建多个enclave线程
    for(int i=0; i< thread_num; ++i)
    {
      args[i].in = (void*)enclaveFile;
      args[i].i = i + 1;
      pthread_create(&threads[i], NULL, create_enclave, (void*)&(args[i]));
    }

**优化策略：**

1. **任务分区**：将大型工作负载分散到多个enclave。
2. **线程池**：维护一个预创建的enclave池，以避免创建开销。
3. **负载均衡**：均匀分配工作以实现最大吞吐量。

参考：`demo/host/host.c#L89-L95 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/host/host.c>`_

Enclave生命周期管理
-------------------

Enclave的创建和销毁是昂贵的操作。优化这些阶段：

.. mermaid::

    sequenceDiagram
        participant Host
        participant Driver
        participant Enclave

        Host->>Driver: PLenclave_create()
        Note over Driver: 内存分配
        Note over Driver: ELF加载
        Note over Driver: 安全初始化
        Driver-->>Host: 返回enclave ID

        loop 应用逻辑
            Host->>Driver: PLenclave_run()
            Driver->>Enclave: 执行
            Enclave-->>Driver: 返回结果
            Driver-->>Host: 返回主机
        end

        Host->>Driver: PLenclave_destroy()
        activate Driver
        Note over Driver: 释放资源
        deactivate Driver

**优化策略：**

1. **一次创建，多次运行**：避免频繁创建和销毁enclave。
2. **Enclave池**：维护一个已初始化的enclave池以供重用。
3. **延迟销毁**：如果enclave可能很快再次需要，不要立即销毁。

参考：`penglai-enclave.h#L30-L35 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h>`_

加密操作优化
------------

Penglai SDK包括用于安全目的的加密操作。这些可以进行优化：

1. **批量证明**：当多个enclave需要证明时，批量操作。
2. **重用密钥**：尽可能避免重新生成加密密钥。
3. **考虑硬件加速**：在可用时利用硬件加密加速器。

.. code-block:: c

    // 证明示例
    printf("host:%d: enclave attest\n", i);
    PLenclave_attest(enclave, NONCE);

参考：`demo/host/host.c#L42-L44 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/host/host.c>`_

性能监控和剖析
--------------

为了系统地优化你的enclave应用程序：

1. **识别瓶颈**：使用剖析工具找到最耗时的操作。
2. **测量影响**：在优化前后进行基准测试以确保改进。
3. **监控enclave指标**：跟踪内存使用、执行时间和上下文切换频率。

最佳实践总结
------------

.. list-table::
   :widths: 20 40
   :header-rows: 1

   * - 优化领域
     - 最佳实践
   * - 上下文切换
     - 批量操作，最小化切换
   * - 数据传输
     - 使用高效数据结构，最小化复制
   * - 内存管理
     - 预分配缓冲区，重用内存
   * - 计算
     - 优化算法，在可能时利用SIMD
   * - 并行化
     - 将工作分散到多个enclave
   * - 生命周期
     - 一次创建enclave并重用

通过应用这些优化策略，你可以在保持安全保证的同时显著提高Penglai Enclave应用程序的性能。
---------------------------------------------------------------------------------------

提供性能测量和分析工具。
