// Vulkan layer for frame timing. Linux x86_64 / i686. Only successful queue presentations
// contribute timestamps. No framebuffer reads, image copies, or rendering commands.
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <stdatomic.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <stdlib.h>
#include <time.h>
#include <pthread.h>
#include <stdio.h>
#include <limits.h>
#include <errno.h>

// Minimal Vulkan loader layer ABI, v2. Opaque Vulkan objects stay in the loader.
// https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderLayerInterface.md
typedef void (*Proc)(void);
typedef Proc (*Get)(void *, const char *);
typedef int32_t (*Create)(const void *,const void *,void **);
typedef int32_t (*CreateDevice)(void *,const void *,const void *,void **);
typedef int32_t (*Present)(void *,const void *);
typedef void (*Destroy)(void *,const void *);
typedef struct Link { struct Link *next; Get instance, other; } Link;
typedef struct Header { int type; const struct Header *next; } Header;
typedef struct { Header header; int function; Link *link; } Chain;
typedef struct { Header header; uint32_t version; Get instance, device, physical; } Interface;
typedef struct Dispatch {
    void *key, *handle;
    Get get, physical;
    Destroy destroy;
    Present present;
    struct Dispatch *next;
} Dispatch;
static Dispatch *instances, *devices;
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static Proc instance_proc(void *,const char *);
static Proc device_proc(void *,const char *);
static Proc physical_proc(void *,const char *);

static Chain *link_info(const Header *info,int type) {
    for (const Header *p=info->next;p;p=p->next)
        if (p->type==type && ((const Chain *)p)->function==0) return (Chain *)p;
    return NULL;
}
static void *key_of(void *handle) {
    void *key=NULL;
    if (handle) memcpy(&key,handle,sizeof key);
    return key;
}
static void add(Dispatch **head,Dispatch *d) {
    pthread_mutex_lock(&lock);
    d->next=*head;
    *head=d;
    pthread_mutex_unlock(&lock);
}
static Dispatch *lookup(Dispatch **head,void *h,int remove_entry) {
    void *key=key_of(h);
    pthread_mutex_lock(&lock);
    Dispatch **p=head;
    while (*p && (*p)->key!=key) p=&(*p)->next;
    Dispatch *d=*p;
    if (d && remove_entry) *p=d->next;
    pthread_mutex_unlock(&lock);
    return d;
}

// Private, bounded rolling buffer shared with metrics.py, one per process.
enum { COUNT=4096 };
typedef struct { _Atomic uint64_t serial, ns[COUNT]; } Frames;
_Static_assert(sizeof(Frames) == 4097 * 8, "Frame ABI mismatch");
static Frames *buffer;
static pid_t owner;
static char filename[PATH_MAX];
static pthread_once_t started=PTHREAD_ONCE_INIT;
static pthread_mutex_t writer=PTHREAD_MUTEX_INITIALIZER;
static void begin_stream(void) {
    // No confundir la interfaz de los lanzadores con el juego.
    const char *skip[]={"steam","steamwebhelper","heroic","Heroic","gamescope",NULL};
    for (int i=0;skip[i];i++)
        if (program_invocation_short_name && !strcmp(program_invocation_short_name,skip[i])) return;
    // Los contenedores pueden sustituir XDG_CACHE_HOME por una ruta por juego.
    const char *paths[]={FROST_CACHE,getenv("XDG_CACHE_HOME"),NULL};
    int fd=-1;
    for (int i=0;paths[i] && fd<0;i++) {
        if (paths[i][0]!='/') continue;
        int n=snprintf(filename,sizeof filename,"%s/tuf-frost-frames-%ld-XXXXXX",paths[i],(long)getpid());
        if (n>0 && (size_t)n<sizeof filename) fd=mkostemp(filename,O_CLOEXEC);
    }
    if (fd<0) return;
    if (!ftruncate(fd,sizeof(Frames))) {
        void *map=mmap(NULL,sizeof(Frames),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        if (map!=MAP_FAILED) { buffer=map; owner=getpid(); }
    }
    close(fd);
    if (!buffer) unlink(filename);
}
__attribute__((destructor)) static void end_stream(void) {
    if (buffer) {
        munmap(buffer,sizeof(Frames));
        if (owner==getpid()) unlink(filename);
    }
}
static int32_t submit(void *queue,const void *info) {
    Dispatch *d=lookup(&devices,queue,0);
    if (!d || !d->present) return -7; // VK_ERROR_EXTENSION_NOT_PRESENT
    int32_t status=d->present(queue,info);
    if (status==0 || status==1000001003) { // VK_SUCCESS or VK_SUBOPTIMAL_KHR
        pthread_once(&started,begin_stream);
        if (buffer) {
            struct timespec now;
            pthread_mutex_lock(&writer);
            clock_gettime(CLOCK_MONOTONIC,&now);
            uint64_t i=atomic_load_explicit(&buffer->serial,memory_order_relaxed);
            atomic_store_explicit(&buffer->ns[i%COUNT],(uint64_t)now.tv_sec*1000000000+now.tv_nsec,memory_order_relaxed);
            atomic_store_explicit(&buffer->serial,i+1,memory_order_release);
            pthread_mutex_unlock(&writer);
        }
    }
    return status;
}
static int32_t create_instance(const void *info,const void *alloc,void **out) {
    Chain *chain=link_info(info,47); // VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO
    if (!chain || !chain->link) return -3;
    Get next=chain->link->instance, physical=chain->link->other;
    Create create=(Create)next(NULL,"vkCreateInstance");
    if (!create) return -3;
    Dispatch *d=calloc(1,sizeof *d);
    if (!d) return -1;
    chain->link=chain->link->next;
    int32_t status=create(info,alloc,out);
    if (status) {free(d);return status;}
    d->key=key_of(*out); d->handle=*out; d->get=next; d->physical=physical;
    d->destroy=(Destroy)next(*out,"vkDestroyInstance");
    add(&instances,d);
    return 0;
}
static int32_t create_device(void *physical,const void *info,const void *alloc,void **out) {
    Chain *chain=link_info(info,48); // VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO
    Dispatch *instance=lookup(&instances,physical,0);
    if (!chain || !chain->link || !instance) return -3;
    Get next=chain->link->other;
    CreateDevice create=(CreateDevice)chain->link->instance(instance->handle,"vkCreateDevice");
    if (!create || !next) return -3;
    Dispatch *d=calloc(1,sizeof *d);
    if (!d) return -1;
    chain->link=chain->link->next;
    int32_t status=create(physical,info,alloc,out);
    if (status) {free(d);return status;}
    d->key=key_of(*out); d->handle=*out; d->get=next;
    d->destroy=(Destroy)next(*out,"vkDestroyDevice");
    d->present=(Present)next(*out,"vkQueuePresentKHR");
    add(&devices,d);
    return 0;
}
static void destroy_instance(void *h,const void *alloc) {
    Dispatch *d=lookup(&instances,h,1);
    if (d) {d->destroy(h,alloc);free(d);}
}
static void destroy_device(void *h,const void *alloc) {
    Dispatch *d=lookup(&devices,h,1);
    if (d) {d->destroy(h,alloc);free(d);}
}
static Proc device_proc(void *h,const char *name) {
    if (!strcmp(name,"vkGetDeviceProcAddr")) return (Proc)device_proc;
    Dispatch *d=lookup(&devices,h,0);
    if (!d) return NULL;
    if (!strcmp(name,"vkDestroyDevice")) return (Proc)destroy_device;
    if (!strcmp(name,"vkQueuePresentKHR") && d->present) return (Proc)submit;
    return d->get(h,name);
}
static Proc physical_proc(void *h,const char *name) {
    Dispatch *d=lookup(&instances,h,0);
    return d && d->physical ? d->physical(h,name) : NULL;
}
static Proc instance_proc(void *h,const char *name) {
    if (!strcmp(name,"vkGetInstanceProcAddr")) return (Proc)instance_proc;
    if (!strcmp(name,"vkGetDeviceProcAddr")) return (Proc)device_proc;
    if (!strcmp(name,"vkCreateInstance")) return (Proc)create_instance;
    if (!strcmp(name,"vkCreateDevice")) return (Proc)create_device;
    if (!strcmp(name,"vkDestroyInstance")) return (Proc)destroy_instance;
    if (!strcmp(name,"vkDestroyDevice")) return (Proc)destroy_device;
    if (!strcmp(name,"vkQueuePresentKHR")) return (Proc)submit;
    Dispatch *d=lookup(&instances,h,0);
    return d ? d->get(h,name) : NULL;
}
__attribute__((visibility("default")))
int32_t vkNegotiateLoaderLayerInterfaceVersion(Interface *iface) {
    if (!iface || iface->version<2) return -3;
    iface->version=2;
    iface->instance=instance_proc;
    iface->device=device_proc;
    iface->physical=physical_proc;
    return 0;
}
