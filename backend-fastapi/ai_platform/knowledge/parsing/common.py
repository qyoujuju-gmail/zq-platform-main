"""
Excel 嵌入图片等公共工具（参考  common_handle.py）
"""
import io
import logging
import traceback
from io import BytesIO
from typing import Dict
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile

from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.packaging.relationship import get_dependents, get_rels_path
from openpyxl.xml.constants import REL_NS, SHEET_DRAWING_NS, SHEET_MAIN_NS

from .image_store import ImageBlob

logger = logging.getLogger(__name__)

# ZIP 解压安全限制
MAX_ZIP_DEPTH = 5
MAX_ZIP_ENTRY_BYTES = 50 * 1024 * 1024  # 50MB

try:
    from PIL import Image as PILImage
    from PIL import ImageFile
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    PILImage.MAX_IMAGE_PIXELS = None
except ImportError:
    PILImage = None


def _parse_element(element) -> dict:
    data = {}
    xdr_namespace = '{%s}' % SHEET_DRAWING_NS
    queue = [element]
    targets = []
    while queue:
        node = queue.pop(0)
        children_tags = [child.tag for child in node]
        if xdr_namespace + 'nvPicPr' in children_tags:
            targets.append(node)
            continue
        for child in node:
            queue.append(child)
    for target in targets:
        c_nv_pr = embed = ''
        for child in target:
            if child.tag == xdr_namespace + 'nvPicPr':
                c_nv_pr = child[0].attrib.get('name', '')
            elif child.tag == xdr_namespace + 'blipFill':
                embed = child[0].attrib.get('{%s}embed' % REL_NS, '')
        if c_nv_pr:
            data[c_nv_pr] = embed
    return data


def _parse_element_sheet_xml(element) -> list:
    data = []
    xdr_namespace = '{%s}' % SHEET_MAIN_NS
    queue = [element]
    targets = []
    while queue:
        node = queue.pop(0)
        if xdr_namespace + 'f' in [c.tag for c in node]:
            targets.append(node)
            continue
        for child in node:
            queue.append(child)
    for target in targets:
        for child in target:
            if child.tag == xdr_namespace + 'f' and child.text:
                data.append(child.text)
    return data


def _handle_images(deps, archive: ZipFile) -> list:
    images = []
    if not PILImage:
        return images
    for dep in deps:
        try:
            image_io = archive.read(dep.target)
            image = OpenpyxlImage(BytesIO(image_io))
            image.embed = dep.id
            image.target = dep.target
            images.append(image)
        except Exception as e:
            logger.warning(f'读取 Excel 图片失败 {dep.target}: {e}')
    return images


def xlsx_embed_cells_images(buffer: bytes) -> Dict[str, ImageBlob]:
    """解析 xlsx 单元格嵌入图片，返回 cell_value -> ImageBlob"""
    result: Dict[str, ImageBlob] = {}
    try:
        archive = ZipFile(BytesIO(buffer))
        if 'xl/cellimages.xml' not in archive.namelist():
            return result
        deps = get_dependents(archive, get_rels_path('xl/cellimages.xml'))
        image_rel = _handle_images(deps, archive)
        sheet_list = {}
        for item in archive.namelist():
            if not item.startswith('xl/worksheets/sheet'):
                continue
            key = item.split('/')[-1].split('.')[0].split('sheet')[-1]
            sheet_list[key] = _parse_element_sheet_xml(fromstring(archive.read(item)))
        cell_images_xml = _parse_element(fromstring(archive.read('xl/cellimages.xml')))
        cell_images_rel = {img.embed: img for img in image_rel}
        for cnv, embed in cell_images_xml.items():
            cell_images_xml[cnv] = cell_images_rel.get(embed)
        for key, img in cell_images_xml.items():
            if img is None:
                continue
            all_cells = [
                cell for sheet in sheet_list.values() if sheet
                for cell in sheet if isinstance(cell, str) and key in cell
            ]
            for cell in all_cells:
                try:
                    image_bytes = archive.read(img.target)
                    pil_image = PILImage.open(BytesIO(image_bytes))
                    out = BytesIO()
                    pil_image.save(out, format='JPEG')
                    result[cell] = ImageBlob(file_name=f'{key}.jpg', content=out.getvalue(), mime_type='image/jpeg')
                except Exception as e:
                    logger.warning(f'处理嵌入图片失败: {e}')
    except Exception as e:
        logger.warning(f'xlsx_embed_cells_images 失败: {e}\n{traceback.format_exc()}')
    return result


def post_cell_image_ref(cell_value: str, image_dict: dict, image_ref_fn) -> str:
    image = image_dict.get(cell_value)
    if image is not None and image_ref_fn:
        return image_ref_fn(image)
    return str(cell_value).replace('\n', '<br>').replace('|', '&#124;')
