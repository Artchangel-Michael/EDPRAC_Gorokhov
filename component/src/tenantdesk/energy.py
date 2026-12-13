def calculate(n, idle=220, maximum=924, threads=344, vcpu=4, pue=1.54, t_request=0.088169, t_background=1540.48):
    e_idle=idle*vcpu/threads*24
    e_dynamic=(maximum-idle)/threads*(t_request*n+t_background)/3600
    total=(e_idle+e_dynamic)*pue/1000
    return dict(N=n,E_idle=e_idle,E_dynamic=e_dynamic,dynamic_percent=100*e_dynamic/(e_idle+e_dynamic),E_day=total,E_request=total*1000/n,utilization_percent=100*(t_request*n+t_background)/(vcpu*86400))
