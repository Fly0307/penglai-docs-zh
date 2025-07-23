停止、恢复和销毁 (Penglai-TVM)
========================================

本教程介绍如何停止、恢复或销毁飞地。主机可以强制停止或销毁飞地。不受信任的主机触发的DOS攻击不在讨论范围内。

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
  test-stop
  loop

测试脚本
>>>>>>>>>>>>>

::

  sh install.sh 
  ./test-stop loop

主机应用程序
------------

.. code-block:: c

  // 另一个主机线程
  // 停止正在运行的飞地
  int PLenclave_stop(struct PLenclave *PLenclave);
  // 恢复已停止的飞地
  int PLenclave_resume(struct PLenclave *PLenclave);
  // 销毁飞地
  int PLenclave_destroy(struct PLenclave *PLenclave);

当飞地正在运行时，另一个主机线程可以使用 ``PLenclave_stop`` 接口停止正在运行的飞地。运行中的飞地将被中断，监控器将存储其上下文。
主机可以使用 ``PLenclave_resume`` 恢复已停止的飞地，飞地将从上次停止点继续运行。
主机可以使用 ``PLenclave_destory`` 销毁飞地并回收其资源。
主机不能销毁已经退出的飞地。

.. attention::
            
    ``PLenclave_destroy`` 也可以销毁 *服务器飞地* 和 *影子飞地*。在销毁这些特殊类型的飞地之前，您需要确保服务器飞地或影子飞地稍后不会被调用。
    
    ``PLenclave_stop`` 和 ``PLenclave_resume`` 不能用于停止/恢复 *服务器飞地* 或 *影子飞地*，因为它们不是可运行的实例。
