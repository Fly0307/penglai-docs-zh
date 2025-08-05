SDK概述
=========

Penglai-SDK中musl的使用及注意事项
----------------------------------

Penglai-SDK中集成了musl C库作为飞地应用的标准C库实现，以下是关于其使用和注意事项的详细说明：

musl简介
~~~~~~~~

musl是一个轻量级的C标准库实现，在Penglai-SDK中作为飞地应用的标准库使用。它提供了符合POSIX标准的C库函数，使开发者能够在飞地内编写常规C代码。

编译与链接
~~~~~~~~~~

- SDK通过 `app.mk <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/app.mk#L8-L16>`_ 文件定义了musl的链接方式
- 飞地应用通过静态链接方式与musl库链接：``LDFLAGS = -static -L$(SDK_LIB_DIR) -L$(MUSL_LIB_DIR) -lpenglai-enclave-eapp -lc``
- musl库在编译时使用了 ``--disable-shared`` 选项，确保所有库文件都被静态链接

内存配置与限制
~~~~~~~~~~~~~~

根据 `musl.config.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/docs/musl.config.md#L5-L10>`_ 文档，musl在飞地中有两个重要的内存配置参数：

- **brk_size**：默认为4096 * 32字节（128KB）
- **mmap_size**：默认为4096 * 64字节（256KB）

这两个参数在 `app.lds <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/app.lds#L20-L34>`_ 链接脚本中定义，分别用于堆内存和内存映射区域。

自定义内存配置
~~~~~~~~~~~~~~

- 如果需要运行大型应用，可以通过构建SDK时指定更大的内存区域
- 构建命令示例：

  .. code-block:: bash

     PENGLAI_SDK=$(pwd) CUSTOM_BRK_SIZE=4096*256 CUSTOM_MMAP_SIZE=4096*8192 make -j8

架构支持
~~~~~~~~

- musl在Penglai-SDK中专门针对RISC-V架构进行了配置
- 使用riscv64-unknown-linux-gnu-工具链进行编译

注意事项
~~~~~~~~

- 由于飞地内存受限，使用标准库函数时应注意内存使用效率
- 部分需要操作系统支持的系统调用在飞地环境中可能无法正常工作
- 大型应用程序可能需要调整内存配置参数
- 飞地应用与musl的静态链接会增加飞地二进制文件大小

使用流程
~~~~~~~~

- SDK首先编译musl库（``make -C musl``）
- 飞地应用通过app.mk链接到编译好的musl静态库
- 每个示例应用（如 `demo/aes/Makefile <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/aes/Makefile>`_）都会引用app.mk进行编译和链接

.. seealso::
   
   - :doc:`Penglai-SDK/index_zh` - Penglai SDK完整文档
   - :doc:`7-enclave-concepts_zh` - 飞地技术概念
   - :doc:`6-architecture-overview_zh` - 系统架构概览
