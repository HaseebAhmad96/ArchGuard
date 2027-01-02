import { LoaderCircle } from 'lucide-react'
import type { useRequest } from '../api'
export function Status({ request }: { request: ReturnType<typeof useRequest> }) {
  return (
    <>
      {request.error && (
        <p className="notice" role="alert">
          {request.error}
        </p>
      )}
      {request.busy && (
        <div className="row" role="status">
          <LoaderCircle className="animate-spin" />
          Waiting for server · {request.elapsed}s{' '}
          <button className="btn" type="button" onClick={request.cancel}>
            Cancel
          </button>
        </div>
      )}
    </>
  )
}
