影子飞地 (Penglai-TVM)
==============================

本教程介绍Penglai中的影子飞地。影子飞地是一个干净的模板，另一个飞地可以从影子飞地分叉以实现快速启动。
影子飞地适用于需要使用单一源代码自动扩展多个飞地实例的场景。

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
  fork-host

测试脚本
>>>>>>>>>>>>>

::

  sh install.sh
  ./fork-host hello-world

主机应用程序
------------

.. code-block:: c

    struct elf_args* enclaveFile = malloc(sizeof(struct elf_args));
    char * eappfile = argv[1];
    elf_args_init(enclaveFile, eappfile);

    if(!elf_valid(enclaveFile))
    {
        printf("error when initializing enclaveFile\n");
        goto out;
    }

    struct PLenclave* enclave = malloc(sizeof(struct PLenclave)); 
    struct enclave_args* params = malloc(sizeof(struct enclave_args));
    PLenclave_init(enclave);
    enclave_args_init(params);
    //将飞地标记为影子飞地
    params->type = SHADOW_ENCLAVE;

    if(PLenclave_create(enclave, enclaveFile, params) < 0 )
    {
        printf("host: failed to create enclave\n");
    }

我们提出了 `影子飞地 <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP>`_ 来加速飞地初始化。
创建影子飞地类似于创建普通飞地，只需要在创建参数中将飞地类型设置为 ``SHADOW_ENCLAVE``。
创建影子飞地后，它将返回其eid。分叉的飞地可以使用此影子飞地eid来初始化一个新的飞地实例。

.. code-block:: c

    enclave->fd = fd;
    enclave->user_param.eid = eid;
    enclave->eid = eid;
    PLenclave_run(enclave)

主机可以从单个影子飞地分叉多个飞地实例。每个飞地实例都不会相互干扰，拥有自己的栈和堆。

从影子飞地分叉新的飞地实例可以减少度量开销，这在快速启动和自动扩展场景中非常适用。
