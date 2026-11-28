import http from './http'

export const getTeacherDashboard = () => http.get('/teacher/dashboard')
export const getTeacherCourses = (params) => http.get('/teacher/courses', { params })
export const getTeacherCategories = () => http.get('/teacher/categories')
export const getTeacherCourse = (id) => http.get(`/teacher/courses/${id}`)
export const createTeacherCourse = (payload) => http.post('/teacher/courses', payload)
export const updateTeacherCourse = (id, payload) => http.patch(`/teacher/courses/${id}`, payload)
export const getCourseStudents = (id, params) => http.get(`/teacher/courses/${id}/students`, { params })
export const saveGrade = (courseId, studentId, payload) =>
  http.put(`/teacher/courses/${courseId}/students/${studentId}/grade`, payload)
export const getGradeHistory = (courseId, studentId, params) =>
  http.get(`/teacher/courses/${courseId}/students/${studentId}/grade-history`, { params })
