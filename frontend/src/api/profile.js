import http from './http'

export const getProfile = () => http.get('/profile')
export const updateProfile = (payload) => http.patch('/profile', payload)
export const getAvatar = () => http.get('/profile/avatar', { responseType: 'blob' })
export const uploadAvatar = (file) => {
  const formData = new FormData()
  formData.append('avatar', file)
  return http.post('/profile/avatar', formData)
}
export const changePassword = (payload) => http.put('/profile/password', payload)
