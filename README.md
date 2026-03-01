# Image Annotation Platform

Enterprise-grade image annotation platform supporting:
- Bounding Box annotations
- Polygon/Segmentation annotations
- Keypoint annotations
- Classification labels

## Features

- Multi-user collaboration
- Task management and assignment
- Review workflow
- LLM Vision API pre-annotation
- Private model pre-annotation
- Multiple export formats (YOLO, COCO, VOC)

## Quick Start

```bash
# Install dependencies
make install

# Start development servers
make dev
```

## Project Structure

```
annotation-platform/
├── apps/
│   ├── frontend/         # React + TypeScript frontend
│   ├── backend/          # FastAPI backend
│   └── model-service/    # Model inference service
├── packages/
│   └── shared-types/     # Shared TypeScript types
├── infra/
│   └── docker/           # Docker configurations
└── docs/                 # Documentation
```
