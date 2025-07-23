使用QEMU运行Penglai-TVM
==============================

环境要求
------------------------
Penglai使用Docker进行构建，并使用子模块跟踪不同组件。

因此，构建和运行penglai-demo的唯一要求是：

+ `Docker <https://docs.docker.com/>`_：用于构建/运行Penglai
+ Git：用于下载源代码
 
获取源代码
----------------
Penglai-TVM的源代码可在 `这里 <https://github.com/Penglai-Enclave/Penglai-Enclave-TVM>`_ 获取，点击链接跳转到我们的Git仓库。
您可以使用以下脚本克隆我们的项目。
::

  git clone https://github.com/Penglai-Enclave/Penglai-Enclave-TVM.git

构建
---------
进入penglai-enclave目录，cd ``Penglai-Enclave-TVM``

然后，
:: 

  git submodule update --init --recursive

最后，使用我们的Docker镜像构建penglai：
::

  ./docker_cmd.sh build

当构建过程完成后，您就可以运行penglai了。

.. warning::
             在当前版本中，构建可能会失败但不会停止构建程序。因此，您需要检查构建输出并确保没有错误。

运行
--------
进入 ``Penglai-Enclave-TVM`` 目录

输入，
:: 
  
    ./docker_cmd.sh qemu

如果一切正常，您将进入一个由Qemu启动的已安装Penglai的Linux终端。

使用用户名：``root`` 和密码：``penglai`` 进入终端。

**安装enclave驱动**
:: 
   
    sh install.sh

然后，您可以运行一个演示，例如，一个hello-world enclave，使用
::
   
    ./host hello-world
  
这里，host是一个enclave调用者，它将启动一个enclave（名称来自输入）。
