import os

# 获取当前工作目录
current_directory = os.getcwd()
print("当前工作目录为：", current_directory)

# 列出当前目录下的所有文件和文件夹
files_and_dirs = os.listdir(current_directory)
print("当前目录下的文件和文件夹有：", files_and_dirs)
