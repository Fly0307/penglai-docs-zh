Hello World (Penglai-TVM)
===========================

本教程介绍如何在Penglai-TVM中运行hello-world示例。
运行一个飞地(enclave)需要两部分：主机应用程序和飞地应用程序。主机应用程序是在主机内核中运行的不可信部分，可以创建或运行飞地。
飞地应用程序是在飞地内运行的可信部分。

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
  hello-world
  host

测试脚本
>>>>>>>>>>>>>

::

  sh install.sh
  ./host hello-world


  

主机应用程序
------------
.. code-block:: c

    #include "penglai-enclave.h"
    #include <stdlib.h>
    #include <pthread.h>

    struct args
    {
        void* in;
        int i;
    };

    void* create_enclave(void* args0)
    {
        struct args *args = (struct args*)args0;
        void* in = args->in;
        int i = args->i;
        int ret = 0, result = 0;
        
        struct PLenclave* enclave = malloc(sizeof(struct PLenclave));
        struct enclave_args* params = malloc(sizeof(struct enclave_args));
        PLenclave_init(enclave);
        enclave_args_init(params);

        struct elf_args *enclaveFile = (struct elf_args *)in;
        
        if(PLenclave_create(enclave, enclaveFile, params) < 0)
        {
            printf("host:%d: failed to create enclave\n", i);
        }
        else
        {
            while (result = PLenclave_run(enclave))
            {
                printf("[ERROR] host: result %d val is wrong!\n", result);
                goto free_enclave;
            }
            printf("host: exit enclave is successful \n");
        }
        printf("host: PLenclave run is finish \n");

    free_enclave:  
        free(enclave);
        free(params);

        pthread_exit((void*)0);
    }

    int main(int argc, char** argv)
    {
        if(argc <= 1)
        {
            printf("Please input the enclave ELF file name\n");
        }

        int thread_num = 1;
        if(argc == 3)
        {
            thread_num = atoi(argv[2]);
            if(thread_num <= 0)
            {
            printf("error number\n");
            return -1;
            }
        }

        pthread_t* threads = (pthread_t*)malloc(thread_num * sizeof(pthread_t));
        struct args* args = (struct args*)malloc(thread_num * sizeof(struct args));

        struct elf_args* enclaveFile = malloc(sizeof(struct elf_args));
        char* eappfile = argv[1];
        elf_args_init(enclaveFile, eappfile);
        
        if(!elf_valid(enclaveFile))
        {
            printf("error when initializing enclaveFile\n");
            goto out;
        }

        for(int i=0; i< thread_num; ++i)
        {
            args[i].in = (void*)enclaveFile;
            args[i].i = i + 1;
            pthread_create(&threads[i], NULL, create_enclave, (void*)&(args[i]));
        }

        for(int i =0; i< thread_num; ++i)
        {
            pthread_join(threads[i], (void**)0);
        }
        printf("host: after exit the thread\n");
    out:
        elf_args_destroy(enclaveFile);
        free(enclaveFile);
        free(threads);
        free(args);

        return 0;
    }

这是一个基本的主机应用程序，用于操作飞地。有一些主机端与飞地相关的API，如 ``PLenclave_create``、``PLenclave_run`` 等。
您可以在我们的 :doc:`用户手册 <../Penglai-manual/User-Manual-TVM_zh>` 中找到更多详细信息。

Penglai-TVM支持在单个主机中运行多个飞地。因此，主机可以使用pthread创建具有单个飞地文件的多个实例。

有三个基本结构用于操作飞地：``struct elf_args``、``struct PLenclave`` 和 ``struct enclave_args``。
``struct elf_args`` 记录给定飞地的ELF文件。``struct PLenclave`` 是主机用来创建、运行飞地的主要飞地结构。
``struct enclave_args`` 存储所有飞地参数，用于飞地创建、运行等。

您可以使用以下API初始化上述结构。

.. code-block:: c 

  elf_args_init(enclaveFile, eappfile)

  PLenclave_init(enclave)
  
  enclave_args_init(params)

如何运行飞地
>>>>>>>>>>>>>>>>>>>>>>>>>
我们提供了几个接口来操作飞地。

.. code-block:: c

  PLenclave_create(enclave, enclaveFile, params)

我们使用此接口创建飞地。监控器将实例化一个飞地实例并返回相应的 ``eid``。
通过不同的参数，主机可以创建不同类型的飞地：:doc:`影子飞地 <Tutorial-Penglai-TVM-shadow-enclave_zh>`、:doc:`服务器飞地 <Tutorial-Penglai-TVM-server-enclave_zh>` 等。

创建后，飞地不会运行，直到有人调用 ``PLenclave_run``。

.. code-block:: c

  result = PLenclave_run(enclave)

主机调用此API运行已创建的飞地。飞地线程不会返回到主机，除非：(1) 飞地已完成并退出。(2) 飞地执行ocall并需要返回用户级别进行处理。
如果飞地成功完成，返回结果(非返回值)保持为零。
飞地的返回值存储在返回参数中：``enclave->user_param.retval``

飞地应用程序
--------------

.. code-block:: c

    #include "eapp.h"
    #include <stdlib.h>

    int hello(unsigned long * args)
    {
        printf("hello world!\n");
        EAPP_RETURN(0);
    }

    int EAPP_ENTRY main(){
        unsigned long * args;
        EAPP_RESERVE_REG;
        hello(args);
    }

对于一个非常简单的示例：在飞地中运行hello-world。它只需要对原始程序进行微小修改。
首先，您需要在飞地源文件中包含飞地头文件 ``eapp.h``。
其次，在跳转到真正的飞地主函数之前，您需要调用宏 ``EAPP_RESERVE_REG`` 来保留飞地上下文。

我们修改了musl库以支持飞地中的 ``printf``。因此您可以直接在飞地中调用 ``printf``。
这个请求将被重定向到主机内核进行处理。您可以在Penglai-TVM的 :doc:`用户手册 <../Penglai-manual/User-Manual-TVM_zh>` 中找到有关libc支持的API的更多详细信息。
