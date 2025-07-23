飞地-飞地和飞地-主机之间的IPC (Penglai-TVM)
============================================================

本教程介绍如何在Penglai-TVM中实现飞地-飞地和飞地-主机之间的IPC（进程间通信）。
基本上，有两种方法实现IPC：共享缓冲区和所有权转移。我们将在本教程中介绍这两种方法。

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

    // 为飞地分配共享内存
    unsigned long shm_size = 0x1000 * 4;
    int shmid = PLenclave_shmget(shm_size);
    void* shm = PLenclave_shmat(shmid, 0);

    // 将内容写入共享内存
    // memcpy(shm, CONTENT, shm_size);

    caller_params->shmid = shmid;
    caller_params->shm_offset = 0;
    caller_params->shm_size = shm_size;

    // 为飞地分配中继/薛定谔页面
    unsigned long mm_arg_size = 0x1000 * 4;
    int mm_arg_id = PLenclave_schrodinger_get(mm_arg_size);
    void* mm_arg = PLenclave_schrodinger_at(mm_arg_id, 0);

    // 将内容写入薛定谔/中继页面（所有权转移内存）
    // memcpy(mm_arg, CONTENT, mm_arg_size);

    // 飞地需要一个索引
    char enclave_name[15];
    sprintf(enclave_name, "test-caller");
    strcpy(caller_params->name, enclave_name);

    if(PLenclave_create(caller_enclave, caller_enclaveFile, caller_params) < 0 )
    {
        printf("host: failed to create caller_enclave\n");
        goto out;
    }

    // 在飞地运行前将薛定谔页面分配给飞地
    if(mm_arg_id > 0 && mm_arg)
        PLenclave_set_mem_arg(caller_enclave, mm_arg_id, 0, mm_arg_size);

    PLenclave_run(caller_enclave);


飞地-主机通信有两种方法：共享内存和所有权转移。

共享内存
>>>>>>>>>>>>>>

对于共享内存，我们为主机提供以下接口来分配和分配共享内存：

.. code-block:: c
  
    int PLenclave_shmget(unsigned long size);
    void* PLenclave_shmat(int shmid, void* addr);
    int PLenclave_shmdt(int shmid, void* addr);
    int PLenclave_shmctl(int shmid);

+ ``PLenclave_shmget`` 使用给定大小获取共享内存ID。每个ID绑定一定范围的共享内存。
+ ``PLenclave_shmat`` 使用给定的共享内存ID获取相应的共享内存地址，并将共享内存映射到主机地址空间。
+ ``PLenclave_shmdt`` 从主机地址空间取消映射共享内存。
+ ``PLenclave_shmctl`` 撤销共享内存ID，没有人可以使用此ID检索共享内存。

共享内存将同时映射到主机和飞地地址空间。因此主机和飞地可以同时使用此内存。

以下是与共享内存相关的几个飞地参数：

.. code-block:: c

    enclave_params->shmid = shmid;
    enclave_params->shm_offset = 0;
    enclave_params->shm_size = shm_size;

主机需要在创建飞地之前设置这些参数。

所有权转移内存
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>

对于所有权转移内存，我们将主机的所有权转移内存称为 ``薛定谔页面``，飞地的称为 ``中继页面``。
我们为主机提供以下接口来分配和分配薛定谔页面：

.. code-block:: c
  
    int PLenclave_schrodinger_get(unsigned long size);
    void* PLenclave_schrodinger_at(int id, void* addr);
    int PLenclave_schrodinger_dt(int id, void* addr);
    int PLenclave_schrodinger_ctl(int id);

+ ``PLenclave_schrodinger_get`` 使用给定大小获取薛定谔页面ID。每个ID绑定一定范围的薛定谔页面。
+ ``PLenclave_schrodinger_at`` 使用给定的薛定谔页面ID获取相应的薛定谔页面地址，并将薛定谔页面映射到主机地址空间。
+ ``PLenclave_schrodinger_dt`` 从主机地址空间取消映射薛定谔页面。
+ ``PLenclave_schrodinger_ctl`` 撤销薛定谔页面ID，没有人可以使用此ID检索薛定谔页面。

薛定谔页面只能映射到主机或飞地中的一个。当分配薛定谔页面时，它们首先映射到主机空间。因此主机可以像正常内存一样读/写这些页面。
当飞地运行时，监控器将确保所有薛定谔页面在主机中取消映射，并重新映射到飞地。因此飞地可以读/写这些页面。
薛定谔页面用于防御检查时间到使用时间（TOCTTOU）攻击，并可以实现零拷贝通信。

.. code-block:: c

    PLenclave_set_mem_arg(enclave, mm_arg_id, 0, mm_arg_size);

主机可以使用此函数将薛定谔页面与给定飞地绑定。

飞地应用程序
------------

主机-飞地IPC
>>>>>>>>>>>>>>>>>

.. code-block:: c
  
    // 获取共享内存中的内容
    int *shm = (int *)args[10];
    unsigned shm_size = (unsigned long) args[11];

    // 获取中继/薛定谔页面中的内容（零拷贝）
    int *relay_page = (int *)args[13];
    unsigned relay_page_size = (unsigned long) args[14];

您可以在相应的寄存器中获取共享内存和中继页面（薛定谔页面）。

``a0`` 和 ``a1`` 为共享内存保留（共享内存基地址和大小），``a3`` 和 ``a4`` 为中继页面保留（中继页面基地址和大小）。
飞地可以直接使用此内存。

飞地-飞地IPC
>>>>>>>>>>>>>>>>>>>>

与主机-飞地IPC类似，飞地-飞地IPC也可以使用两种方法：一种是共享内存，另一种是所有权转移（飞地中的中继页面）。

对于 ``共享内存``，主机可以将单个共享内存分配给多个飞地。因此，这些飞地可以共享相同的内存。

对于 ``中继页面``，我们在飞地库中定义了一个IPC结构。

.. code-block:: c

    struct call_enclave_arg_t
    {
    unsigned long req_arg;
    unsigned long resp_val;
    unsigned long req_vaddr;
    unsigned long req_size;
    unsigned long resp_vaddr;
    unsigned long resp_size;
    };

在此IPC结构中，我们定义了请求和响应参数。对于请求参数，可以在寄存器或转移的内存中传递。
响应参数的格式与请求参数类似，支持返回寄存器和转移的内存。飞地中使用的转移内存可以通过以下接口分配：

.. code-block::

   req_vaddr = eapp_mmap(NULL, size);

我们还在eapp库中定义了飞地调用，可以支持对 :doc:`服务器飞地 <Tutorial-Penglai-TVM-server-enclave_zh>` 的同步IPC调用。
调用者飞地将等待直到被调用者返回。
IPC结构是调用参数，可以在调用者和被调用者飞地之间转移。
IPC结构中定义的转移内存将更改其所有权并重新映射到目标飞地。
此机制确保只有一个飞地可以访问此内存范围。

.. code-block::

    struct call_enclave_arg_t call_arg;
    call_arg.req_arg = arg0;
    call_arg.req_vaddr = req_vaddr;
    call_arg.req_size = size;
    call_enclave(server_handle, &call_arg);

您可以在 :doc:`tutorial-penglai-tvm-server-enclave <Tutorial-Penglai-TVM-server-enclave_zh>` 中找到有关服务器飞地以及如何实现调用者飞地和服务器飞地之间IPC的更多详细信息。
