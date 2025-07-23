服务器飞地 (Penglai-TVM)
==============================


本教程介绍Penglai中的服务器飞地。服务器飞地是一种特殊类型的飞地，它不会运行，直到其他飞地调用它。
通过服务器飞地，我们可以在Penglai中实现飞地链。服务器飞地可以作为独立的库或操作系统服务器等。

前提条件
-------------
在使用本教程之前，请确保您已完成 :doc:`入门指南 <../Getting-started/intro_zh>`。

在当前版本中，我们使用ramfs作为根文件系统，因此需要预先将所有文件构建到ramfs中。
为简化此过程，我们定义了一个宏 ``SDK_FILES``，所有在 ``SDK_FILES`` 中定义的文件将在构建阶段添加到initramfs中。
当机器启动时，所有这些文件都存在于 **root** 目录中。

确保本教程中请求的所有文件都已添加到 ``SDK_FILES`` 中。

所需文件
>>>>>>>>>>>>>>>

::

  penglai.ko
  install.sh
  test-caller
  caller
  server
  server1

测试脚本
>>>>>>>>>>>>>

::

  sh install.sh
  ./test-caller caller server server1

主机应用程序
------------

.. code-block:: c

    server:
        server_enclaveFile = malloc(sizeof(struct elf_args));
        char *server_eappfile = argv[2];
        elf_args_init(server_enclaveFile, server_eappfile);

        if(!elf_valid(server_enclaveFile))
        {
            printf("host:error when initializing server_enclaveFile\n");
            goto out;
        }

        server_enclave = malloc(sizeof(struct PLenclave));
        server_params = malloc(sizeof(struct enclave_args));
        PLenclave_init(server_enclave);
        enclave_args_init(server_params);
        strcpy(server_params->name, "test-server");
        server_params->type = SERVER_ENCLAVE;

        if(PLenclave_create(server_enclave, server_enclaveFile, server_params) < 0)
        {
            printf("host:failed to create server_enclave\n");
            goto out;
        }

创建服务器飞地类似于普通飞地。要创建服务器飞地，您只需要在飞地创建参数中将飞地类型设置为 ``SERVER_ENCLAVE``，并为服务器飞地分配一个唯一名称。
飞地名称在调用此服务器飞地时用作标识。

.. code-block::c

  server_params->type = SERVER_ENCLAVE;
  strcpy(server_params->name, "test-server");

主机不需要运行服务器飞地，实际上，服务器飞地不能单独运行。服务器飞地可以被其他飞地或服务器飞地调用，并重用它们的主机上下文。

.. attention::

    目前，服务器飞地只能顺序调用。我们将稍后支持并发的服务器飞地调用。

当不再需要服务器飞地时，主机可以使用以下API销毁服务器飞地：

.. code-block:: c
 
  PLenclave_destroy(server1_enclave);


飞地应用程序
-------------

调用方飞地
>>>>>>>>>>>>>>>>>

.. code-block:: c
  
    unsigned long server_handle = acquire_enclave(server_name); 
    struct call_enclave_arg_t call_arg;
    call_enclave(server_handle, &call_arg);

在调用方飞地中，它首先需要通过飞地名称获取服务器飞地句柄。检索到服务器飞地句柄后，调用方飞地可以调用此服务器飞地并传递IPC结构。您可以在 :doc:`tutorial-penglai-tvm-ipc <Tutorial-Penglai-TVM-ipc_zh>` 中找到有关飞地-飞地之间IPC的更多详细信息。
调用方飞地将等待直到服务器飞地返回。

被调用方飞地
>>>>>>>>>>>>>>>>

.. code-block:: c

    unsigned long caller_arg0 = args[10];
    void* caller_vaddr = (void*)args[11];
    unsigned long caller_size = args[12];

对于服务器飞地，它可以在寄存器中检索调用方IPC参数。``a0`` 保留存储在寄存器中的IPC参数。``a1`` 和 ``a2`` 指示IPC结构中定义的转移内存范围。
服务器飞地可以直接访问此内存范围。

当服务器飞地返回时，它还需要定义一个返回IPC结构，并调用SERVER_RETURN返回到调用方飞地。

.. code-block:: c

    ret_arg.resp_vaddr = vaddr;
    ret_arg.resp_size = size;
    ret_arg.resp_val = value;
    SERVER_RETURN(&ret_arg);

调用方飞地可以接收返回的IPC结构并继续运行。
