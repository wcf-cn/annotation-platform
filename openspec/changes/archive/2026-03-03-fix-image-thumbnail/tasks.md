## 1. 前端 API 修改

- [x] 1.1 修改 imagesApi.getFileUrl 方法，使用 fetch 获取图片并返回 blob URL

## 2. 前端组件修改

- [x] 2.1 修改 ImagesPage 组件，使用 state 管理图片 blob URLs
- [x] 2.2 添加 useEffect 在组件卸载时释放 blob URLs

## 3. 测试验证

- [x] 3.1 验证图片缩略图正常显示
- [x] 3.2 验证内存正确释放
