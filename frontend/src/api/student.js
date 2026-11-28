import http from './http'

export const getStudentDashboard = () => http.get('/student/dashboard')
export const getCourses = (params) => http.get('/courses', { params })
export const getCourse = (id) => http.get(`/courses/${id}`)
export const getCourseCategories = () => http.get('/courses/categories')
export const selectCourse = (id) => http.post(`/student/courses/${id}/enroll`)
export const dropCourse = (id) => http.delete(`/student/courses/${id}/enroll`)
export const getMyCourses = (params) => http.get('/student/courses', { params })
export const getGrades = (params) => http.get('/student/grades', { params })
