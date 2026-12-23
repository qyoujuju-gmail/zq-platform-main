/**
 * 地区相关 API
 */
import { get, post } from '../utils/request'

/**
 * 获取省份列表
 */
export function getProvincesApi() {
  return get('/api/core/regions/provinces')
}

/**
 * 获取城市列表
 * @param {string} provinceCode 省份编码
 */
export function getCitiesApi(provinceCode) {
  return get('/api/core/regions/cities', { province_code: provinceCode })
}

/**
 * 获取区县列表
 * @param {string} cityCode 城市编码
 */
export function getAreasApi(cityCode) {
  return get('/api/core/regions/areas', { city_code: cityCode })
}

/**
 * 获取街道列表
 * @param {string} areaCode 区县编码
 */
export function getStreetsApi(areaCode) {
  return get('/api/core/regions/streets', { area_code: areaCode })
}

/**
 * 获取村庄列表
 * @param {string} streetCode 街道编码
 */
export function getVillagesApi(streetCode) {
  return get('/api/core/regions/villages', { street_code: streetCode })
}

/**
 * 获取地区树形数据
 * @param {number} level 层级 1-5
 */
export function getRegionTreeApi(level = 3) {
  return get('/api/core/regions/tree', { level })
}
