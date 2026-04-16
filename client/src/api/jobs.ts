import axios from 'axios'
import type { Job, JobSummary, RowError, CreateJobResponse, CsvType, NormalizedRecord } from '../types'

const api = axios.create({ baseURL: '' })

export async function createJob(csvType: CsvType): Promise<CreateJobResponse> {
  const { data } = await api.post<CreateJobResponse>('/jobs', { csv_type: csvType })
  return data
}

export async function listJobs(): Promise<Job[]> {
  const { data } = await api.get<Job[]>('/jobs')
  return data
}

export async function getJob(jobId: string): Promise<Job> {
  const { data } = await api.get<Job>(`/jobs/${jobId}`)
  return data
}

export async function getJobSummary(jobId: string): Promise<JobSummary> {
  const { data } = await api.get<JobSummary>(`/jobs/${jobId}/summary`)
  return data
}

export async function getJobErrors(jobId: string): Promise<RowError[]> {
  const { data } = await api.get<RowError[]>(`/jobs/${jobId}/errors`)
  return data
}

export async function getJobRecords(jobId: string): Promise<NormalizedRecord[]> {
  const { data } = await api.get<NormalizedRecord[]>(`/jobs/${jobId}/records`)
  return data
}
