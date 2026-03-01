"""
Data export service for converting annotations to various formats.
Supports YOLO, COCO, and Pascal VOC formats.
"""
import json
import xml.etree.ElementTree as ET
from xml.dom import minidom
from typing import Any
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.annotation import Annotation
from app.models.image import Image
from app.models.label import Label, LabelCategory


class ExportService:
    """Service for exporting annotations to various formats."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def export_coco(self, project_id: str) -> dict[str, Any]:
        """Export annotations in COCO format."""
        # Get project with all related data
        result = await self.db.execute(
            select(Project)
            .options(
                selectinload(Project.label_categories).selectinload(LabelCategory.labels)
            )
            .where(Project.id == project_id)
        )
        project = result.scalar_one_or_none()
        if not project:
            raise ValueError("Project not found")

        # Get all annotations for project
        result = await self.db.execute(
            select(Annotation)
            .options(selectinload(Annotation.image))
            .join(Image)
            .where(Image.id == Annotation.image_id)
            .where(Annotation.image_id.in_(
                select(Image.id).where(Image.uploaded_by.in_(
                    select(Project.creator_id).where(Project.id == project_id)
                ))
            ))
        )
        # Simpler query - get all annotations for images in project tasks
        from app.models.task import Task, TaskImage
        result = await self.db.execute(
            select(Annotation)
            .options(selectinload(Annotation.image), selectinload(Annotation.label))
            .join(TaskImage, TaskImage.image_id == Annotation.image_id)
            .join(Task, Task.id == TaskImage.task_id)
            .where(Task.project_id == project_id)
        )
        annotations = result.scalars().all()

        # Build COCO format
        categories = []
        for cat in project.label_categories:
            categories.append({
                "id": int(cat.id.hex[:8], 16) % 10000,  # Generate numeric ID
                "name": cat.name,
                "supercategory": cat.type,
            })

        images = []
        coco_annotations = []
        annotation_id = 1

        seen_images = set()
        for ann in annotations:
            img = ann.image
            if img.id not in seen_images:
                images.append({
                    "id": int(img.id.hex[:8], 16) % 10000,
                    "file_name": img.filename,
                    "width": img.width,
                    "height": img.height,
                })
                seen_images.add(img.id)

            # Convert annotation data to COCO format
            image_id = int(img.id.hex[:8], 16) % 10000
            category_id = int(ann.label.category_id.hex[:8], 16) % 10000 if ann.label else 0

            if ann.annotation_type == "bbox":
                bbox = ann.data
                coco_annotations.append({
                    "id": annotation_id,
                    "image_id": image_id,
                    "category_id": category_id,
                    "bbox": [bbox["x"], bbox["y"], bbox["width"], bbox["height"]],
                    "area": bbox["width"] * bbox["height"],
                    "iscrowd": 0,
                })
            elif ann.annotation_type == "polygon":
                points = ann.data.get("points", [])
                segmentation = [[coord for point in points for coord in point]]
                # Calculate area
                n = len(points)
                area = 0.0
                for i in range(n):
                    j = (i + 1) % n
                    area += points[i][0] * points[j][1]
                    area -= points[j][0] * points[i][1]
                area = abs(area) / 2.0

                # Calculate bbox
                xs = [p[0] for p in points]
                ys = [p[1] for p in points]
                bbox = [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]

                coco_annotations.append({
                    "id": annotation_id,
                    "image_id": image_id,
                    "category_id": category_id,
                    "segmentation": segmentation,
                    "area": area,
                    "bbox": bbox,
                    "iscrowd": 0,
                })
            elif ann.annotation_type == "keypoint":
                kp = ann.data
                coco_annotations.append({
                    "id": annotation_id,
                    "image_id": image_id,
                    "category_id": category_id,
                    "keypoints": [kp["x"], kp["y"], kp.get("visibility", 2)],
                    "num_keypoints": 1,
                })

            annotation_id += 1

        return {
            "images": images,
            "annotations": coco_annotations,
            "categories": categories,
        }

    async def export_yolo(self, project_id: str) -> dict[str, str]:
        """Export annotations in YOLO format."""
        # Get project data
        result = await self.db.execute(
            select(Project)
            .options(selectinload(Project.label_categories))
            .where(Project.id == project_id)
        )
        project = result.scalar_one_or_none()
        if not project:
            raise ValueError("Project not found")

        # Build category name to index mapping
        category_map = {}
        for i, cat in enumerate(project.label_categories):
            category_map[cat.name] = i

        # Get annotations
        from app.models.task import Task, TaskImage
        result = await self.db.execute(
            select(Annotation)
            .options(selectinload(Annotation.image), selectinload(Annotation.label))
            .join(TaskImage, TaskImage.image_id == Annotation.image_id)
            .join(Task, Task.id == TaskImage.task_id)
            .where(Task.project_id == project_id)
        )
        annotations = result.scalars().all()

        # Group by image
        annotations_by_image: dict[str, list] = {}
        for ann in annotations:
            if ann.image_id not in annotations_by_image:
                annotations_by_image[ann.image_id] = []
            annotations_by_image[ann.image_id].append(ann)

        # Generate YOLO format files
        output = {}
        for image_id, image_annotations in annotations_by_image.items():
            ann = image_annotations[0]
            img = ann.image
            lines = []

            for a in image_annotations:
                if a.annotation_type == "bbox" and a.label:
                    bbox = a.data
                    # Normalize coordinates
                    x_center = (bbox["x"] + bbox["width"] / 2) / img.width
                    y_center = (bbox["y"] + bbox["height"] / 2) / img.height
                    w = bbox["width"] / img.width
                    h = bbox["height"] / img.height

                    class_id = category_map.get(a.label.name, 0) if a.label else 0
                    lines.append(f"{class_id} {x_center} {y_center} {w} {h}")

            if lines:
                output[f"{Path(img.filename).stem}.txt"] = "\n".join(lines)

        return output

    async def export_voc(self, project_id: str) -> dict[str, str]:
        """Export annotations in Pascal VOC format."""
        # Get project data
        result = await self.db.execute(
            select(Project)
            .options(selectinload(Project.label_categories))
            .where(Project.id == project_id)
        )
        project = result.scalar_one_or_none()
        if not project:
            raise ValueError("Project not found")

        # Get annotations
        from app.models.task import Task, TaskImage
        result = await self.db.execute(
            select(Annotation)
            .options(selectinload(Annotation.image), selectinload(Annotation.label))
            .join(TaskImage, TaskImage.image_id == Annotation.image_id)
            .join(Task, Task.id == TaskImage.task_id)
            .where(Task.project_id == project_id)
        )
        annotations = result.scalars().all()

        # Group by image
        annotations_by_image: dict[str, list] = {}
        for ann in annotations:
            if ann.image_id not in annotations_by_image:
                annotations_by_image[ann.image_id] = []
            annotations_by_image[ann.image_id].append(ann)

        # Generate VOC XML files
        output = {}
        for image_id, image_annotations in annotations_by_image.items():
            ann = image_annotations[0]
            img = ann.image

            annotation = ET.Element("annotation")

            folder = ET.SubElement(annotation, "folder")
            folder.text = "images"

            filename = ET.SubElement(annotation, "filename")
            filename.text = img.filename

            size = ET.SubElement(annotation, "size")
            width = ET.SubElement(size, "width")
            width.text = str(img.width)
            height = ET.SubElement(size, "height")
            height.text = str(img.height)
            depth = ET.SubElement(size, "depth")
            depth.text = "3"

            for a in image_annotations:
                if a.annotation_type == "bbox" and a.label:
                    obj = ET.SubElement(annotation, "object")

                    name = ET.SubElement(obj, "name")
                    name.text = a.label.name if a.label else "unknown"

                    pose = ET.SubElement(obj, "pose")
                    pose.text = "Unspecified"

                    truncated = ET.SubElement(obj, "truncated")
                    truncated.text = "0"

                    difficult = ET.SubElement(obj, "difficult")
                    difficult.text = "0"

                    bndbox = ET.SubElement(obj, "bndbox")
                    bbox = a.data
                    xmin = ET.SubElement(bndbox, "xmin")
                    xmin.text = str(int(bbox["x"]))
                    ymin = ET.SubElement(bndbox, "ymin")
                    ymin.text = str(int(bbox["y"]))
                    xmax = ET.SubElement(bndbox, "xmax")
                    xmax.text = str(int(bbox["x"] + bbox["width"]))
                    ymax = ET.SubElement(bndbox, "ymax")
                    ymax.text = str(int(bbox["y"] + bbox["height"]))

            # Pretty print XML
            xml_str = ET.tostring(annotation, encoding="unicode")
            dom = minidom.parseString(xml_str)
            output[f"{Path(img.filename).stem}.xml"] = dom.toprettyxml(indent="  ")

        return output
