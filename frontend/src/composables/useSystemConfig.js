import { ref } from 'vue'
import api, { asForm, apiErrorMessage } from '../services/api'

export function useSystemConfig() {
  const config = ref({
    enforce_spacing_rules: false,
    allow_self_registration: true,
    site_announcement: '',
    seating_plan_active_days: 7,
  })
  const errorMessage = ref('')

  async function fetchConfig() {
    try {
      const res = await api.get('/settings/system-config/')
      config.value = res.data.config
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    }
  }

  async function updateConfig(newConfig) {
    try {
      const res = await api.post('/settings/system-config/', asForm({
        enforce_spacing_rules: newConfig.enforce_spacing_rules ? 'true' : 'false',
        allow_self_registration: newConfig.allow_self_registration ? 'true' : 'false',
        site_announcement: newConfig.site_announcement,
        seating_plan_active_days: newConfig.seating_plan_active_days,
      }))
      config.value = res.data.config
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  return { config, errorMessage, fetchConfig, updateConfig }
}
